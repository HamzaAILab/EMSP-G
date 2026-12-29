"""First-solution DFS and resumable experiments. No model fitting."""

from collections import Counter
import argparse, json, platform, random, sys, os
from pathlib import Path
from time import perf_counter
from importlib.metadata import version
import yaml
from .dataset import FAMILIES, generate, digest, seed
from .constraints import CSP
from .heuristics import choose, methods
from .model import branch


class Limit(Exception):
    pass


def solve(p, m, c, s, trace=None):
    rng = random.Random(s)
    weights = [1] * len(p.rels)
    stats = Counter(
        dict.fromkeys(
            "nodes decisions backtracks probes failed_probes sweeps unconverged joker_candidates zero_scores tied_nodes all_zero_nodes".split(),
            0,
        )
    )

    def check():
        if perf_counter() - start >= c["seconds"]:
            raise Limit("TIMEOUT")

    def dfs(D, changed=None):
        check()
        stats["nodes"] += 1
        D = p.propagate(D, changed, weights)
        check()
        if D is None:
            return None
        if all(len(a) == 1 for a in D):
            x = tuple(a[0] for a in D)
            if not p.valid(x):
                raise AssertionError("Verification failed")
            check()
            return x
        stats["decisions"] += 1
        i, v = choose(p, D, m, weights, rng, c, stats, check)
        for row in ((v,), tuple(u for u in D[i] if u != v)):
            if trace is not None:
                trace.append((i, row))
            x = dfs(branch(D, i, row), i)
            if x is not None:
                return x
            stats["backtracks"] += 1
            if stats["backtracks"] >= c["backtracks"]:
                raise Limit("BACKTRACK_LIMIT")
        return None

    x = None
    error = ""
    start = perf_counter()
    try:
        x = dfs(p.D)
        status = "SAT" if x is not None else "UNSAT"
    except Limit as e:
        status = str(e)
    except Exception as e:
        status, error = "ERROR", repr(e)
    return dict(
        stats,
        status=status,
        error=error,
        seconds=perf_counter() - start,
        solution=x,
        verified=status == "SAT",
        root=status == "SAT" and stats["decisions"] == 0,
    )


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    tmp.replace(path)


def run(c, suite, out):
    if (
        min(c[k] for k in (suite, "sweeps", "seconds", "backtracks")) <= 0
        or c["tolerance"] < 0
    ):
        raise ValueError("Invalid settings")
    code = digest([p.read_text() for p in sorted(Path(__file__).parent.glob("*.py"))])
    meta = dict(
        python=sys.version,
        os=platform.platform(),
        cpu=platform.processor() or platform.machine(),
        cores=os.cpu_count(),
        versions={k: version(k) for k in ["PyYAML", "matplotlib", "pytest"]},
        code=code,
    )
    if Path("/proc/cpuinfo").exists():
        meta["cpu"] = next(
            (
                x.split(":")[-1].strip()
                for x in Path("/proc/cpuinfo").read_text().splitlines()
                if x.startswith("model name")
            ),
            meta["cpu"],
        )
    key = digest([c, suite, meta])
    folder = out / "checkpoints" / key
    folder.mkdir(exist_ok=True, parents=True)
    cases = [generate(f, k, c) for f in FAMILIES for k in range(c[suite])]
    save(out / "manifest.json", cases)
    save(out / "settings.json", dict(config=c, suite=suite, metadata=meta, key=key))
    rows = []
    for case in cases:
        p = CSP(case)
        h = digest(case)
        s = seed(c["search_seed"], case["id"])
        for m in methods(case["family"]):
            path = folder / (digest([h, m]) + ".json")
            if path.exists():
                row = json.loads(path.read_text())
            else:
                row = dict(
                    id=case["id"],
                    family=case["family"],
                    method=m,
                    instance_hash=h,
                    seed=s,
                    **solve(p, m, c, s)
                )
                save(path, row)
            if row["verified"] and not p.valid(row["solution"]):
                raise ValueError(path)
            rows.append(row)
    from .evaluate import export

    export(rows, c, out)
    print(suite, len(rows), Counter(r["status"] for r in rows))
    if any(r["status"] in ["ERROR", "UNSAT"] for r in rows):
        raise RuntimeError("Unexpected result in feasible suite")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--suite", choices=["smoke", "pilot"], default="smoke")
    parser.add_argument("--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    run(
        yaml.safe_load(args.config.read_text()),
        args.suite,
        args.out or Path("results") / args.suite,
    )
