"""D1. Compile small relations to bit sets, one bit per satisfying tuple."""

from itertools import product
from collections import deque
from .dataset import dot, runs


def accepts(c, x):
    match c["kind"]:
        case "table":
            return list(x) in c["rows"]
        case "line":
            return runs(x) == c["clue"]
        case "capacity":
            return dot(c["weights"], x) <= c["target"]
        case "profit":
            return dot(c["weights"], x) == c["target"]
        case "different":
            return len(set(x)) == len(x)
        case "counts":
            return all(a <= x.count(v) <= b for v, (a, b) in enumerate(c["bounds"]))
        case _:
            raise ValueError(c)


def require(ok):
    if not ok:
        raise ValueError("Invalid constraint, domain or label")


class Relation:
    def __init__(self, c, D):
        self.scope = q = c["scope"]
        n = len(q)
        require(
            n
            and len(set(q)) == n
            and all(type(i) == int and 0 <= i < len(D) for i in q)
        )
        domains = [D[i] for i in q]
        t = c["kind"]
        if t == "table":
            require(
                all(
                    len(row) == n and all(v in a for v, a in zip(row, domains))
                    for row in c["rows"]
                )
            )
        if t in ("capacity", "profit", "line"):
            require(all(set(a) <= {0, 1} for a in domains))
            if t == "line":
                require(
                    all(type(v) == int and v > 0 for v in c["clue"])
                    and sum(c["clue"]) + len(c["clue"]) - 1 <= n
                )
            else:
                require(
                    len(c["weights"]) == n
                    and all(type(v) == int and v > 0 for v in c["weights"])
                    and type(c["target"]) == int
                    and 0 <= c["target"] <= sum(c["weights"])
                )
        if t == "counts":
            require(
                all(0 <= a <= b <= n for a, b in c["bounds"])
                and all(set(a) <= set(range(len(c["bounds"]))) for a in domains)
            )
        self.masks = {i: dict.fromkeys(D[i], 0) for i in q}
        bit = 1
        for row in product(*domains):
            if accepts(c, row):
                for i, v in zip(q, row):
                    self.masks[i][v] |= bit
                bit <<= 1
        self.full = bit - 1

    def live(self, D):
        bits = self.full
        for i in self.scope:
            mask = 0
            for v in D[i]:
                mask |= self.masks[i][v]
            bits &= mask
        return bits


class CSP:
    def __init__(self, data):
        self.D = D = tuple(tuple(a) for a in data["domains"])
        require(D and len(data["labels"]) == len(set(data["labels"])) == len(D))
        require(
            all(
                a and all(type(v) == int for v in a) and sorted(set(a)) == list(a)
                for a in D
            )
        )
        self.cs = data["constraints"]
        self.rels = [Relation(c, D) for c in self.cs]
        self.inc = [
            [k for k, r in enumerate(self.rels) if i in r.scope] for i in range(len(D))
        ]

    def valid(self, x):
        return (
            len(x) == len(self.D)
            and all(v in a for v, a in zip(x, self.D))
            and all(accepts(c, tuple(x[i] for i in c["scope"])) for c in self.cs)
        )

    def propagate(self, D, changed=None, weights=None):
        """Immutable rows make each branch reversible. Only real failures update weights."""
        a = list(D)
        queue = deque(range(len(self.rels)) if changed is None else self.inc[changed])
        pending = set(queue)
        while queue:
            k = queue.popleft()
            pending.remove(k)
            r = self.rels[k]
            bits = r.live(a)
            if not bits:
                if weights is not None:
                    weights[k] += 1
                return None
            for i in r.scope:
                keep = tuple(v for v in a[i] if bits & r.masks[i][v])
                if keep != a[i]:
                    a[i] = keep
                    for h in self.inc[i]:
                        if h != k and h not in pending:
                            pending.add(h)
                            queue.append(h)
        return tuple(a)
