"""Local EMSP-G comparison dashboard."""

import csv, json, webbrowser, argparse, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import yaml
from src.constraints import CSP
from src.dataset import FAMILIES, generate, seed
from src.heuristics import methods
from src.train import solve

ROOT = Path(__file__).resolve().parent
CONFIG = yaml.safe_load((ROOT / "config.yaml").read_text())
TOKEN = secrets.token_hex(24)


def experiment(params):
    family = params["family"]
    if family not in FAMILIES:
        raise ValueError()
    for key, low, high in [
        ("count", 1, 20),
        ("sweeps", 1, 30),
        ("generation_seed", 0, 999999),
        ("backtracks", 1, 10000),
    ]:
        if type(params[key]) != int or not low <= params[key] <= high:
            raise ValueError()
    cfg = {
        **CONFIG,
        **{k: params[k] for k in ["sweeps", "generation_seed", "backtracks"]},
    }
    rows = []
    for k in range(params["count"]):
        case = generate(family, k, cfg)
        problem = CSP(case)
        s = seed(cfg["search_seed"], case["id"])
        for m in methods(family):
            rows.append(
                dict(
                    id=case["id"],
                    family=family,
                    method=m,
                    seed=s,
                    **solve(problem, m, cfg, s)
                )
            )
    return rows


class Handler(BaseHTTPRequestHandler):
    def respond(self, body, mime):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(403)
        if self.path == "/":
            html = (
                (ROOT / "src/dashboard.html")
                .read_text(encoding="utf8")
                .replace("TOKEN_HERE", TOKEN)
            )
            self.respond(html.encode(), "text/html; charset=utf-8")
        elif self.path == "/pilot":
            with (ROOT / "data/pilot.csv").open() as f:
                self.respond(
                    json.dumps(list(csv.DictReader(f))).encode(), "application/json"
                )
        elif self.path == "/figure":
            self.respond(
                (ROOT / "docs/published-figure-1.png").read_bytes(), "image/png"
            )
        else:
            self.send_error(404)

    def do_POST(self):
        if (
            self.path != "/run"
            or self.headers.get("X-Run") != TOKEN
            or self.headers.get("Origin") != "http://" + self.server.address
        ):
            return self.send_error(403)
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size < 2048:
                raise ValueError()
            rows = experiment(json.loads(self.rfile.read(size)))
        except (KeyError, TypeError, ValueError):
            return self.send_error(400)
        self.respond(json.dumps(rows).encode(), "application/json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.address = "127.0.0.1:" + str(server.server_port)
        url = "http://" + server.address + "/"
        print(url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
