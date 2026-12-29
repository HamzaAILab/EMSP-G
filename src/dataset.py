"""Small synthetic feasibility instances, following blueprint section 2."""

import hashlib, json, random
from itertools import combinations, product, groupby

FAMILIES = ["Nonogram", "Multi-Knapsack", "Random CSP", "Rostering"]


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def seed(base, key):
    return int(digest([base, key])[:12], 16)


def runs(line):
    return [len(list(g)) for v, g in groupby(line) if v]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def generate(f, k, c):
    key = f.replace(" ", "-") + f"-{k:03d}"
    s = seed(c["generation_seed"], key)
    r = random.Random(s)
    cs = []

    def add(t, scope, **kw):
        cs.append(dict(kind=t, scope=list(scope), **kw))

    d = 2
    if f == FAMILIES[0]:
        n = c["grid"]
        labels = [f"r{i}c{j}" for i in range(n) for j in range(n)]
        grid = r.choices([0, 1], k=n * n)
        for i in range(n):
            for a in (range(i * n, (i + 1) * n), range(i, n * n, n)):
                add("line", a, clue=runs(grid[j] for j in a))
    elif f == FAMILIES[1]:
        n = c["items"]
        labels = [f"item{i}" for i in range(n)]

        def weights():
            return [r.randint(1, 9) for _ in range(n)]

        for _ in range(c["capacities"]):
            w = weights()
            add("capacity", range(n), weights=w, target=sum(w) // 2)
        p = weights()
        z = max(
            dot(p, x)
            for x in product(range(2), repeat=n)
            if all(dot(a["weights"], x) <= a["target"] for a in cs)
        )
        add("profit", range(n), weights=p, target=z)
    elif f == FAMILIES[2]:
        n, d = c["variables"], c["values"]
        labels = [f"x{i}" for i in range(n)]
        x = r.choices(range(d), k=n)
        if not 0 <= c["density"] <= 1:
            raise ValueError("density")
        for i, j in sorted(r.sample(list(combinations(range(n), 2)), c["edges"])):
            add(
                "table",
                [i, j],
                rows=[
                    list(t)
                    for t in product(range(d), repeat=2)
                    if t == (x[i], x[j]) or r.random() < c["density"]
                ],
            )
    elif f == FAMILIES[3]:
        d, n = c["workers"], c["days"]
        labels = [f"worker{i}/day{j}" for i in range(d) for j in range(n)]
        days = [r.sample(range(d), d) for _ in range(n)]
        for j in range(n):
            add("different", range(j, n * d, n))
        for i, line in enumerate(zip(*days)):
            add(
                "counts",
                range(i * n, (i + 1) * n),
                bounds=[
                    [max(0, line.count(v) - 1), min(n, line.count(v) + 1)]
                    for v in range(d)
                ],
            )
    else:
        raise ValueError(f)
    return dict(
        id=key,
        family=f,
        seed=s,
        labels=labels,
        domains=[list(range(d)) for _ in labels],
        constraints=cs,
    )
