#!/usr/bin/env python

"""
Smoothing algorithms for scoring n-grams at test time.

    none     the original scoring: count(gram) / total n-grams, with unseen
             n-grams scored as 1 / total
    laplace  add-1:  P(w | ctx) = (c(ctx, w) + 1) / (c(ctx) + V)
    add-k    add-k:  P(w | ctx) = (c(ctx, w) + k) / (c(ctx) + k * V)
    backoff  stupid backoff (Brants et al., 2007):
                 S(w | ctx) = c(ctx, w) / c(ctx)          if c(ctx, w) > 0
                            = alpha * S(w | shorter ctx)  otherwise
             ending at the unigram level, which is add-1 smoothed so tokens
             never seen in training still get a non-zero score.

V is the vocabulary size: every token type seen in training, plus one for
unknown tokens. Note that stupid backoff scores are not true probabilities
(they don't sum to 1), so its loss isn't directly comparable to the others.
"""

from collections import defaultdict

METHODS = ["none", "laplace", "add-k", "backoff"]


class Smoother:
    def __init__(self, counts: dict[int, dict[tuple, int]], n: int,
                 method: str = "none", k: float = 1.0, alpha: float = 0.4):
        """
        `counts` maps each order to that order's n-gram counts, e.g.
        counts[3][("a", "b", "c")] = 7. Order n is always needed; stupid
        backoff also needs every order from 1 to n-1.
        """
        if method not in METHODS:
            raise ValueError(f"Unknown smoothing method: {method!r}")
        if method == "backoff":
            missing = [o for o in range(1, n + 1) if o not in counts]
            if missing:
                raise ValueError(f"Stupid backoff needs counts for orders {missing}")
        self.counts = counts
        self.n = n
        self.method = method
        self.k = 1.0 if method == "laplace" else k
        self.alpha = alpha

        grams = counts[n]
        self.total = sum(grams.values())
        # Every token type that was ever predicted, plus one for <UNK>
        self.vocab = len({g[-1] for g in grams}) + 1
        # c(ctx) for each order: how often each context was followed by anything
        self.context_totals: dict[int, dict[tuple, int]] = {}
        for order in (counts if method == "backoff" else [n]):
            totals: dict[tuple, int] = defaultdict(int)
            for gram, c in counts[order].items():
                totals[gram[:-1]] += c
            self.context_totals[order] = totals

    def describe(self) -> str:
        if self.method == "add-k":
            return f"add-k(k={self.k:g})"
        if self.method == "backoff":
            return f"backoff(alpha={self.alpha:g})"
        return self.method

    def prob(self, gram: tuple) -> float:
        """Score of the last token of `gram` given the tokens before it."""
        if self.method == "none":
            return self.counts[self.n].get(gram, 1) / self.total
        if self.method in ("laplace", "add-k"):
            c = self.counts[self.n].get(gram, 0)
            ctx = self.context_totals[self.n].get(gram[:-1], 0)
            return (c + self.k) / (ctx + self.k * self.vocab)
        return self._backoff(gram)

    def _backoff(self, gram: tuple) -> float:
        weight = 1.0
        for order in range(self.n, 1, -1):
            g = gram[-order:]
            c = self.counts[order].get(g, 0)
            if c:
                return weight * c / self.context_totals[order][g[:-1]]
            weight *= self.alpha
        unigrams = self.counts[1]
        n_unigrams = self.context_totals[1][()]
        return weight * (unigrams.get(gram[-1:], 0) + 1) / (n_unigrams + self.vocab)
