"""Read-only TAXII 2.1 demo for Mallory. Serve only the bundled trial data."""

import argparse
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import NAMESPACE_URL, uuid5

EXAMPLES = Path(__file__).parent / "examples"
MEDIA = "application/taxii+json;version=2.1"
STAGES = ("original", "revised", "revoked")
LOCAL = "http://127.0.0.1:8765"


def collections(stage):
    updates = [f"04-updates/{s}" for s in STAGES[: STAGES.index(stage) + 1]]
    files = {
        "Investigation": ["01-indicators", "02-relationships"],
        "Updates": updates,
        "Provider A": ["05-multiple-sources/provider-a"],
        "Provider B": ["05-multiple-sources/provider-b"],
    }
    for title, names in files.items():
        # Stable dates keep Mallory's incremental cursor valid across restarts.
        rows = []
        for day, name in enumerate(names, 1):
            added = f"2026-12-{day:02d}T10:00:00Z"
            bundle = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))
            rows.extend((added, obj) for obj in bundle["objects"])
        yield {
            "id": str(uuid5(NAMESPACE_URL, f"https://mallory.ai/examples/{title}")),
            "title": title,
            "can_read": True,
            "can_write": False,
            "media_types": ["application/stix+json;version=2.1"],
        }, rows


def objects(rows, query):
    params = parse_qs(query)
    limit = int(params.get("limit", ["500"])[0])
    offset = int(params.get("next", ["0"])[0])
    if limit < 1 or offset < 0:
        raise ValueError("Invalid page")
    if params.get("match[version]") != ["all"]:
        latest = {obj["id"]: obj for _, obj in rows}
        rows = [(t, obj) for t, obj in rows if latest[obj["id"]] is obj]
    if "added_after" in params:
        after = datetime.fromisoformat(params["added_after"][0])
        if after.tzinfo is None:
            raise ValueError("Expected a time zone")
        rows = [(t, obj) for t, obj in rows if datetime.fromisoformat(t) > after]

    page = rows[offset : offset + limit]
    more = offset + limit < len(rows)
    body = {"more": more, "objects": [obj for _, obj in page]}
    if more:
        body["next"] = str(offset + limit)
    headers = {}
    if page:
        headers["X-TAXII-Date-Added-First"] = page[0][0]
        headers["X-TAXII-Date-Added-Last"] = page[-1][0]
    return body, headers


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        headers = {}
        if url.path in self.server.documents:
            body = self.server.documents[url.path]
        elif url.path in self.server.feeds:
            try:
                body, headers = objects(self.server.feeds[url.path], url.query)
            except ValueError:
                return self.send_error(400, "Invalid page or date")
        else:
            return self.send_error(404)
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", MEDIA)
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=STAGES, default="original")
    parser.add_argument(
        "--origin", default=LOCAL, help="Public HTTPS origin of the tunnel"
    )
    args = parser.parse_args()
    origin = args.origin.rstrip("/")
    url = urlsplit(origin)
    if origin != LOCAL and (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or url.path
        or url.query
        or url.fragment
    ):
        parser.error("Use an HTTPS origin such as https://demo.example")

    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as server:
        title = "Mallory invoice trial"
        listing = []
        server.documents = {
            "/taxii2/": {"title": title, "api_roots": [origin + "/api/"]},
            "/api/": {
                "title": title,
                "versions": [MEDIA],
                "max_content_length": 1048576,
            },
            "/api/collections/": {"collections": listing},
        }
        server.feeds = {}
        for info, rows in collections(args.stage):
            listing.append(info)
            path = f"/api/collections/{info['id']}/"
            server.documents[path] = info
            server.feeds[path + "objects/"] = rows
        print(f"Discovery: {origin}/taxii2/   Updates: {args.stage}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
