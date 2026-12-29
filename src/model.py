"""Global survey updates from Ibrahim, Pal & Pesant §2, pp. 75–76."""

from math import log, exp, inf, fsum


def branch(D, i, row):
    return D[:i] + (row,) + D[i + 1 :]


def probes(p, D, A, stats, check):
    out = {}
    for i in A:
        for v in D[i]:
            check()
            out[i, v] = p.propagate(branch(D, i, (v,)), i)
            stats["probes"] += 1
            stats["failed_probes"] += out[i, v] is None
    return out


def normalize(scores, fallback=()):
    peak = max(scores.values())
    if peak == -inf:
        return {v: 1 / len(fallback) if v in fallback else 0.0 for v in scores}
    w = {v: exp(x - peak) for v, x in scores.items()}
    z = fsum(w.values())
    return {v: x / z for v, x in w.items()}


def mass(i, domains, theta):
    """G1/G2 log product, excluding the probed variable."""
    if domains is None:
        return -inf
    total = 0.0
    for j, a in enumerate(domains):
        if i == j or len(a) == len(theta[j]):
            continue
        s = fsum(theta[j][v] for v in a)
        if s <= 0:
            return -inf
        total += log(s)
    return total


def bias(D, A, P, c, stats, check, proxy=False):
    """Synchronous sweeps. Joker intersections are marginal estimates."""
    theta = [dict.fromkeys(a, 1 / len(a)) for a in D]
    joker = dict.fromkeys(A, 0.0)
    shared = {}
    for i in A:
        rows = [P[i, v] for v in D[i]]
        if not proxy and None not in rows:
            shared[i] = [sorted(set.intersection(*map(set, col))) for col in zip(*rows)]
    for step in range(c["sweeps"]):
        check()
        stats["sweeps"] += 1
        new = theta.copy()
        for i in A:
            viable = [v for v in D[i] if P[i, v] is not None]
            new[i] = normalize(
                {v: mass(i, P[i, v], theta) for v in D[i]}, viable or D[i]
            )
        jnew = (
            joker if proxy else normalize({i: mass(i, shared.get(i), theta) for i in A})
        )
        delta = max(
            max(abs(new[i][v] - theta[i][v]) for i in A for v in D[i]),
            max(abs(jnew[i] - joker[i]) for i in A),
        )
        theta, joker = new, jnew
        if step and delta <= c["tolerance"]:
            break
    else:
        stats["unconverged"] += 1
    if not proxy:
        stats["joker_candidates"] += len(A)
        stats["zero_scores"] += sum(x == 0 for x in joker.values())
        stats["tied_nodes"] += len(set(joker.values())) < len(A)
        stats["all_zero_nodes"] += not any(joker.values())
    return theta, joker


def emsp(theta, joker, method):
    """H1/H2, §3. Ordered mappings resolve ties by smallest index or label."""
    i = (max if method == "EMSP-Max" else min)(joker, key=joker.get)
    return i, max(theta[i], key=theta[i].get)
