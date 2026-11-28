"""Serve the exported project under its real GitHub Pages subpath for QA."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--port", type=int, default=8770)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1] / ".local/pages-build/out"


class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        prefix = "/elip-intelligence-lab"
        if path == prefix or path.startswith(prefix + "/"):
            path = path[len(prefix) :] or "/"
        return super().translate_path(path)


ThreadingHTTPServer(
    ("127.0.0.1", args.port), partial(Handler, directory=str(root))
).serve_forever()
