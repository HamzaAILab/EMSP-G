"""Reconstructed comparisons from blueprint §4."""

from math import prod
from .model import probes, bias, emsp

METHODS = [
    "EMSP-Max",
    "EMSP-Min",
    "DomWDeg",
    "IBS (probe)",
    "MaxSD",
    "RndVarVal",
    "G1 proxy",
]


def methods(f):
    return [m for m in METHODS if m != "MaxSD" or f != "Random CSP"]


def choose(p, D, m, w, rng, c, stats, check):
    A = [i for i, a in enumerate(D) if len(a) > 1]
    if m == "RndVarVal":
        i = rng.choice(A)
        return i, rng.choice(D[i])
    if m == "DomWDeg":
        active = [sum(len(D[i]) > 1 for i in r.scope) > 1 for r in p.rels]
        i = min(
            A,
            key=lambda j: len(D[j]) / max(1, sum(w[k] for k in p.inc[j] if active[k])),
        )
        return i, D[i][0]
    if m == "MaxSD":
        counts = {(i, v): 0 for i in A for v in D[i]}
        for r in p.rels:
            bits = r.live(D)
            for i in r.scope:
                if i in A:
                    for v in D[i]:
                        counts[i, v] = max(
                            counts[i, v],
                            (bits & r.masks[i][v]).bit_count() / bits.bit_count(),
                        )
        return max(counts, key=counts.get)
    P = probes(p, D, A, stats, check)
    if m == "IBS (probe)":
        size = prod(map(len, D))
        impact = {k: 1 - prod(map(len, a)) / size if a else 1 for k, a in P.items()}
        i = max(A, key=lambda j: sum(impact[j, v] for v in D[j]) / len(D[j]))
        return i, min(D[i], key=lambda v: impact[i, v])
    if m not in METHODS:
        raise ValueError(m)
    theta, joker = bias(D, A, P, c, stats, check, m == "G1 proxy")
    if m == "G1 proxy":
        return max(P, key=lambda k: theta[k[0]][k[1]])
    return emsp(theta, joker, m)
