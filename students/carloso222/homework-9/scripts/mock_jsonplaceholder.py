"""Local stand-in for the five JSONPlaceholder endpoints used by the plans.

Used to check that the JMeter plans run end to end (samplers, extractors,
assertions, listeners, report generation) without sending any load to the real
service. It is NOT a performance target: its numbers say nothing about
JSONPlaceholder.

Usage:
    python scripts/mock_jsonplaceholder.py --port 8080
    jmeter -n -t jmeter/load_test.jmx -Jhost=localhost -Jport=8080 -Jprotocol=http -Jthreads=5 -Jduration=30 ...
"""

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

POSTS = [
    {
        "userId": (post_id - 1) // 10 + 1,
        "id": post_id,
        "title": f"post {post_id}",
        "body": "lorem ipsum",
    }
    for post_id in range(1, 101)
]
POST_PATH = re.compile(r"^/posts/(\d+)$")
COMMENTS_PATH = re.compile(r"^/posts/(\d+)/comments$")


def comments_of(post_id):
    """The five comments of a post, as JSONPlaceholder returns them."""
    first = (post_id - 1) * 5 + 1
    return [
        {
            "postId": post_id,
            "id": first + n,
            "name": "c",
            "email": "a@b.c",
            "body": "nice",
        }
        for n in range(5)
    ]


class Handler(BaseHTTPRequestHandler):
    """GET /posts, /posts/{id}, /posts/{id}/comments; POST /posts; PUT /posts/{id}."""

    protocol_version = "HTTP/1.1"

    def send_json(self, status, payload):
        """Write a JSON response."""
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        """Parse the request body."""
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):  # pylint: disable=invalid-name
        """List, detail and comments."""
        if self.path == "/posts":
            self.send_json(200, POSTS)
        elif match := POST_PATH.match(self.path):
            post_id = int(match.group(1))
            self.send_json(200, POSTS[post_id - 1] if 1 <= post_id <= 100 else {})
        elif match := COMMENTS_PATH.match(self.path):
            self.send_json(200, comments_of(int(match.group(1))))
        else:
            self.send_json(404, {})

    def do_POST(self):  # pylint: disable=invalid-name
        """Create: echo the body with id 101."""
        if self.path != "/posts":
            self.send_json(404, {})
            return
        self.send_json(201, {**self.read_json(), "id": 101})

    def do_PUT(self):  # pylint: disable=invalid-name
        """Update: echo the body with the id from the path."""
        match = POST_PATH.match(self.path)
        if not match:
            self.send_json(404, {})
            return
        self.send_json(200, {**self.read_json(), "id": int(match.group(1))})

    def log_message(self, format, *args):  # pylint: disable=redefined-builtin
        """Silence the per-request log."""


def main():
    """Serve until interrupted."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Mock JSONPlaceholder on http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
