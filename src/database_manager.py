#!/usr/bin/env python3

import json
import sqlite3
from collections import defaultdict
from typing import Any


def _encode(tokens) -> str:
    """Store a token sequence as JSON so tokens containing spaces stay separate."""
    return json.dumps(list(tokens), ensure_ascii=False)


def _decode(text: str) -> tuple:
    return tuple(json.loads(text))


class DatabaseManager:
    """
    I wish I could just have a giant hash table stored on disk
    But oh well, such is life. I don't have time to build that
    in Python

    There is one table per (tokenizer, n), e.g. grams_c_3. Each row is an
    n-gram split into its context (the first n-1 tokens) and the token that
    follows, with how often it occurred and P(token | context).
    """

    fname: str
    db: Any

    def __init__(self, fname: str = "grams.db"):
        self.fname = fname
        # Several training processes write to this file at once; wait for
        # each other's locks instead of failing with "database is locked".
        self.db = sqlite3.connect(fname, timeout=300)
        self.db.execute("PRAGMA journal_mode=WAL")

    def close(self):
        self.db.close()

    @staticmethod
    def _table(n: int, system: str = "") -> str:
        if system not in ("", "c"):
            raise ValueError(f"Unknown tokenizer system: {system!r}")
        return f"grams_{system or 'char'}_{int(n)}"

    def has_table(self, n: int, system: str = "") -> bool:
        row = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (self._table(n, system),),
        ).fetchone()
        return row is not None

    def save_counts(self, grams: dict[tuple, int], n: int, system: str = ""):
        """
        Replace the stored (system, n) model with these n-gram counts.
        Keys are n-token tuples; values are occurrence counts.
        """
        table = self._table(n, system)

        context_totals: dict[tuple, int] = defaultdict(int)
        for gram, count in grams.items():
            context_totals[gram[:-1]] += count

        rows = (
            (_encode(gram[:-1]), gram[-1], count, count / context_totals[gram[:-1]])
            for gram, count in grams.items()
        )

        with self.db:  # one transaction: commit on success, roll back on error
            self.db.execute(f"DROP TABLE IF EXISTS {table}")
            self.db.execute(f"""CREATE TABLE {table}(
                context TEXT NOT NULL,
                token TEXT NOT NULL,
                n_occurrences INTEGER NOT NULL,
                probability REAL NOT NULL,
                PRIMARY KEY (context, token)
            )""")
            self.db.executemany(f"INSERT INTO {table} VALUES (?, ?, ?, ?)", rows)

    def contexts(self, n: int, system: str = "") -> tuple[list[tuple], list[int]]:
        """All contexts, with how often each occurred (for weighted sampling)."""
        res = self.db.execute(
            f"SELECT context, SUM(n_occurrences) FROM {self._table(n, system)} GROUP BY context"
        )
        contexts, weights = [], []
        for context, total in res:
            contexts.append(_decode(context))
            weights.append(total)
        return contexts, weights

    def next_tokens(self, context, n: int, system: str = "") -> list[tuple[str, float]]:
        """(token, P(token | context)) for every token seen after this context."""
        res = self.db.execute(
            f"SELECT token, probability FROM {self._table(n, system)} WHERE context = ?",
            (_encode(context),),
        )
        return res.fetchall()
