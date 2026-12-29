"""Run directly for the smoke pipeline, or with pytest for all checks."""

from collections import Counter
from pathlib import Path
from itertools import product
import csv, json, random
import pytest, yaml
from src.constraints import CSP
from src.dataset import generate, FAMILIES
from src.model import probes, bias, emsp, normalize
from src.heuristics import METHODS
from src.train import solve, run
from src.evaluate import curve

C = yaml.safe_load(Path("config.yaml").read_text())


def tiny(n, *tables):
    return CSP(
        dict(
            labels=list(range(n)),
            domains=[[0, 1]] * n,
            constraints=[
                dict(kind="table", scope=q, rows=[list(t) for t in rows])
                for q, rows in tables
            ],
        )
    )


def exact(p):
    """D3. Exhaustive concrete marginals and counts of shared completions."""
    S = [x for x in product(*p.D) if p.valid(x)]
    phi = (
        [{v: sum(x[i] == v for x in S) / len(S) for v in a} for i, a in enumerate(p.D)]
        if S
        else None
    )
    shared = [
        len(
            set.intersection(*[{x[:i] + x[i + 1 :] for x in S if x[i] == v} for v in a])
        )
        for i, a in enumerate(p.D)
    ]
    return S, phi, shared


def sweep(p, n):
    A = list(range(len(p.D)))
    stats = Counter()

    def check():
        pass

    P = probes(p, p.D, A, stats, check)
    return bias(p.D, A, P, dict(C, sweeps=n), stats, check)


def test_example():
    p = tiny(3, ([0, 1], [(0, 0), (0, 1), (1, 0)]))
    t, j = sweep(p, 1)
    assert t[0] == pytest.approx({0: 2 / 3, 1: 1 / 3})
    assert j == pytest.approx({0: 0.25, 1: 0.25, 2: 0.5})
    assert emsp(t, j, "EMSP-Max") == (2, 0) and emsp(t, j, "EMSP-Min") == (0, 0)
    _, phi, shared = exact(p)
    assert phi[0] == pytest.approx(t[0]) and shared == [2, 2, 3]
    t2, j2 = sweep(p, 10)
    assert t2 != t and sum(j2.values()) == pytest.approx(1)
    assert all(sum(a.values()) == pytest.approx(1) for a in t2)


def test_correlation_and_zero():
    neq = tiny(2, ([0, 1], [(0, 1), (1, 0)]))
    assert exact(neq)[2] == [0, 0] and sweep(neq, 1)[1] == {0: 0, 1: 0}
    parity = tiny(
        3, ([0, 1, 2], [x for x in product(range(2), repeat=3) if sum(x) % 2 == 0])
    )
    assert exact(parity)[2] == [0] * 3
    assert list(sweep(parity, 1)[1].values()) == pytest.approx([1 / 3] * 3)
    assert normalize({0: float("-inf"), 1: float("-inf")}, [1]) == {0: 0, 1: 1}


def test_restore():
    # x=0 forces y=z=0, contradicting y!=z. x=1 leaves y,z open.
    a = [(0, 0), (1, 0), (1, 1)]
    p = tiny(3, ([0, 1], a), ([0, 2], a), ([1, 2], [(0, 1), (1, 0)]))
    trace = []
    r = solve(p, "DomWDeg", C, 1, trace)
    assert (
        trace[:2] == [(0, (0,)), (0, (1,))]
        and r["backtracks"] == 1
        and p.D == ((0, 1),) * 3
    )
    assert solve(p, "DomWDeg", dict(C, backtracks=1), 1)["status"] == "BACKTRACK_LIMIT"
    assert solve(p, "DomWDeg", dict(C, seconds=0), 1)["status"] == "TIMEOUT"
    for m in METHODS:
        a, b = [], []
        r = solve(p, m, C, 1, a)
        assert r["solution"] == solve(p, m, C, 1, b)["solution"] and a == b
        if m.startswith("EMSP"):
            assert r["failed_probes"] and r["backtracks"] == 0


@pytest.mark.parametrize("m", METHODS)
def test_oracle(m):
    rng = random.Random(2026)
    pairs = list(product(range(2), repeat=2))
    graphs = [
        tiny(3, *[(q, [(0, 1), (1, 0)]) for q in [(0, 1), (1, 2), (0, 2)]]),
        tiny(3),
    ]
    for _ in range(50):
        graphs.append(
            tiny(
                4,
                *[
                    (q, rng.sample(pairs, rng.randint(1, 4)))
                    for q in [(0, 1), (1, 2), (2, 3), (3, 0)]
                ]
            )
        )
    for p in graphs:
        S, _, _ = exact(p)
        r = solve(p, m, C, 2)
        assert r["status"] == ("SAT" if S else "UNSAT")
        if S:
            assert r["solution"] in S


@pytest.mark.parametrize("f", FAMILIES)
def test_families(f):
    cfg = dict(C, grid=3, items=5, variables=4, edges=4, workers=3, days=3)
    data = generate(f, 1, cfg)
    assert data == generate(f, 1, cfg)
    p = CSP(data)
    S, _, _ = exact(p)
    assert S and solve(p, "EMSP-Min", cfg, 9)["solution"] in S
    data["constraints"][0]["scope"][0] = 999
    with pytest.raises(ValueError):
        CSP(data)


def test_budget():
    rows = [
        dict(backtracks=b, verified=v)
        for b, v in [(0, True), (2, True), (1, False), (0, False)]
    ]
    assert curve(rows, "backtracks", 0.1, 10) == [(0.1, 25), (2, 50), (10, 50)]


def test_smoke(tmp_path, monkeypatch):
    import src.train as train
    import matplotlib.pyplot as plt

    panels = []
    monkeypatch.setattr(
        plt,
        "close",
        lambda fig=None: panels.append(len(fig.axes)) if hasattr(fig, "axes") else None,
    )
    rows = run(C, "smoke", tmp_path)
    assert len(rows) == 27 and all(r["verified"] for r in rows)
    assert panels[-1] == 8
    for ext in ["png", "pdf"]:
        assert (tmp_path / ("synthetic." + ext)).stat().st_size > 1000
    groups = {}
    with (tmp_path / "cumulative.csv").open() as file:
        for r in csv.DictReader(file):
            groups.setdefault((r["family"], r["method"], r["metric"]), []).append(
                float(r["percent"])
            )
    assert len(groups) == 54 and all(
        a == sorted(a) and a[-1] == 100 for a in groups.values()
    )
    monkeypatch.setattr(
        train, "solve", lambda *args: pytest.fail("Checkpoint was ignored")
    )
    assert run(C, "smoke", tmp_path) == json.loads(json.dumps(rows))


if __name__ == "__main__":
    run(C, "smoke", Path("results/smoke"))
