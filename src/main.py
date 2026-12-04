#!/usr/bin/env python

"""
author: Micajah Bullard
email: micbul@unc.edu
"""

import argparse
import os
import multiprocessing
from tokenizer import Tokenizer
from file_manager import FileManager
from database_manager import DatabaseManager
from generator import Generator
import numpy as np
import pandas as pd

class Main:
    """The main class, which is where the program begins its execution."""
    def __init__(self, data_dir: str, system: str = "", output: str = "results.csv",
                 db_path: str = "grams.db"):
        self.data_dir = data_dir
        self.system = system    # tokenizer: "" for characters, "c" for C tokens
        self.output = output    # CSV file the test results are written to
        self.db_path = db_path  # SQLite file the n-gram probabilities are saved to

    def train(self, n: int):
        """Train, save and test a single n-gram model, then save its results."""
        self._save_results(self._run(n))

    def train_many(self, ns: list[int]):
        """
        Train, save and test several n-gram models in parallel, one process
        per model, then save all of their results together.
        """
        processes = []
        results = multiprocessing.Queue()  # each worker sends back its result rows
        for n in ns:
            p = multiprocessing.Process(target=self._worker, args=(n, results),
                                        name=f"{n}-gram")
            p.start()
            processes.append(p)
        # Collect before joining: a process can't exit while its queue data is unread
        rows = []
        for _ in processes:
            rows.extend(results.get())

        for p in processes:
            p.join()

        failed = [p.name for p in processes if p.exitcode != 0]
        if failed:
            print(f"Warning: these models failed and have no results: {', '.join(failed)}")
        self._save_results(rows)

    def _run(self, n: int) -> list[dict]:
        """Train an n-gram model, save it to the database, and test it."""
        grams, total = self._train(n)
        # Each process opens its own connection; they can't be shared
        db = DatabaseManager(self.db_path)
        try:
            db.save_counts(grams, n, self.system)
        finally:
            db.close()
        print(f"Saved {len(grams)} {n}-grams to {self.db_path}")
        return self._test(n, grams, total) # a bit on the nose, huh?

    def _worker(self, n: int, results):
        rows = []
        try:
            rows = self._run(n)
        finally:
            # Always report back, even on failure, so the parent never waits forever
            results.put(rows)

    def _save_results(self, rows: list[dict]):
        if not rows:
            print("No results to save.")
            return
        df = pd.DataFrame(rows).sort_values(["n", "file"]).reset_index(drop=True)
        df.to_csv(self.output, index=False)
        print(f"Saved {len(df)} result rows to {self.output}")

    def _train(self, n):
        """You won't believe what this one does!"""
        grams = dict()
        total = 0
        training_dir = os.path.join(self.data_dir, "training")
        for f in os.listdir(training_dir):
            file_buf = FileManager.readFileContents(os.path.join(training_dir, f))
            tokens = Tokenizer.tokenize(file_buf, system=self.system, n=n)
            # It just goes on and on and none of it makes any sense
            # - Backrooms (2026)
            for i in range(n, len(tokens) + 1):
                # The last n tokens, as a tuple so token boundaries are kept
                cur = tuple(tokens[i-n:i])
                # Then we need to add it to grams
                if cur not in grams:
                    grams[cur] = 1
                else:
                    grams[cur] += 1
            total += max(len(tokens) - n + 1, 0)

        return grams, total

    def _test(self, n, grams, total) -> list[dict]:
        """
        This one actually just calculates negative log loss over the test data.
        Returns one result row per test file.
        """
        rows = []
        nll = 0
        count = 0
        testing_dir = os.path.join(self.data_dir, "testing")
        for f in os.listdir(testing_dir):
            file_buf = FileManager.readFileContents(os.path.join(testing_dir, f))
            tokens = Tokenizer.tokenize(file_buf, system=self.system, n=n)
            file_nll = 0
            file_count = 0
            unseen = 0
            for i in range(n, len(tokens) + 1):
                gram = tuple(tokens[i-n:i])
                if gram not in grams:
                    file_nll -= np.log(1 / total)
                    unseen += 1
                else:
                    file_nll -= np.log(grams[gram] / total)
                file_count += 1

            rows.append({
                "n": n,
                "tokenizer": self.system or "char",
                "file": f,
                "test_ngrams": file_count,
                "unseen_ngrams": unseen,
                "nll": file_nll,
                "avg_nll": file_nll / file_count if file_count else float("nan"),
                "train_total": total,
            })
            nll += file_nll
            count += file_count
        avg = nll / count if count else float("nan")
        print(f"""
        === {n} GRAMS ===
        Testing Loss:   {nll}
        Avg Loss:       {avg}
        Total Seen:     {total}
        =================
        """)
        return rows

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Train and test an n-gram model, or generate code from one.")
    parser.add_argument("data_dir", nargs="?", default="data",
                        help="folder containing training/ and testing/ (default: data)")
    parser.add_argument("--n", type=int, default=3,
                        help="which n-gram model to train, or to generate with (default: 3)")
    parser.add_argument("--tokenizer", choices=["char", "c"], default="char",
                        help="char: raw characters (default); c: C tokens via Pygments")
    parser.add_argument("--output", default="results.csv",
                        help="CSV file to save test results to (default: results.csv)")
    parser.add_argument("--db", default="grams.db",
                        help="SQLite file for n-gram probabilities (default: grams.db)")
    parser.add_argument("--multi", type=int, nargs="+", metavar="N",
                        help="instead of --n, train several models in parallel, one "
                             "process each, e.g. --multi 2 3 4 or --multi $(seq 2 15)")
    gen = parser.add_argument_group("generation (uses an already-trained model; skips training)")
    gen.add_argument("--generate", metavar="FILE.c",
                     help="write generated code to this file instead of training")
    gen.add_argument("--length", type=int, default=5000,
                     help="stop after this many tokens if no end token has been "
                          "generated yet (default: 5000)")
    gen.add_argument("--seed", type=int, help="random seed, for repeatable output")
    args = parser.parse_args()
    system = "" if args.tokenizer == "char" else "c"

    if args.multi and args.generate:
        parser.error("--multi is for training; use --n to pick the model to generate with")
    for n in args.multi or [args.n]:
        if n < 1:
            parser.error(f"n must be at least 1 (got {n})")

    if args.generate:
        db = DatabaseManager(args.db)
        try:
            g = Generator(db, args.n, system, args.seed)
            count = g.write(args.generate, args.length)
        except ValueError as e:
            parser.error(str(e))
        finally:
            db.close()
        print(f"Wrote {count} generated tokens to {args.generate}")
        if not g.finished:
            print(f"Note: hit the --length limit of {args.length} before an end token.")
    else:
        m = Main(args.data_dir, system, args.output, args.db)
        if args.multi:
            m.train_many(sorted(set(args.multi)))
        else:
            m.train(args.n)
