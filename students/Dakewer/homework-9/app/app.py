"""Blog REST API: the application under test (Option B).

The default configuration is a deliberately straightforward "first version":
  * no index on comments.post_id
  * GET /posts looks up each author with its own query (N+1)
  * no caching

Two environment variables switch on fixes so their effect can be measured:
  APP_JOIN=1   GET /posts uses a single JOIN
  APP_CACHE=1  GET /posts is cached in memory for 2 seconds per worker
The comments index is created by the seeding step (see seed.py).
"""
import atexit
import json
import os
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from flask import Flask, g, jsonify, request

from seed import DB_PATH

USE_JOIN = os.environ.get("APP_JOIN") == "1"
USE_CACHE = os.environ.get("APP_CACHE") == "1"
CACHE_TTL = 2.0
STATS_DIR = os.environ.get("APP_STATS_DIR")

app = Flask(__name__)
local = threading.local()
stats_lock = threading.Lock()
stats = {"queries": 0, "db_seconds": 0.0, "requests": 0}
cache = {"expires": 0.0, "value": None}


def get_db():
    if not hasattr(local, "db"):
        local.db = sqlite3.connect(DB_PATH, timeout=5)
        local.db.row_factory = sqlite3.Row
        local.db.execute("PRAGMA synchronous=NORMAL")
    return local.db


def query(sql, args=(), write=False):
    """Run one statement and record how long the database took."""
    db = get_db()
    start = time.perf_counter()
    if write:
        with db:
            result = db.execute(sql, args)
    else:
        result = db.execute(sql, args).fetchall()
    elapsed = time.perf_counter() - start
    with stats_lock:
        stats["queries"] += 1
        stats["db_seconds"] += elapsed
    return result


def write_stats():
    """Publish this worker's counters once per second for the monitor."""
    target = Path(STATS_DIR) / f"worker-{os.getpid()}.json"
    while True:
        with stats_lock:
            snapshot = json.dumps(stats)
        tmp = target.with_suffix(".tmp")
        tmp.write_text(snapshot)
        os.replace(tmp, target)
        time.sleep(1)


if STATS_DIR:
    Path(STATS_DIR).mkdir(parents=True, exist_ok=True)
    threading.Thread(target=write_stats, daemon=True).start()


@app.before_request
def count_request():
    g.start = time.perf_counter()
    with stats_lock:
        stats["requests"] += 1


def post_json(row, author):
    return {"id": row["id"], "userId": row["user_id"], "author": author,
            "title": row["title"], "body": row["body"]}


def latest_posts():
    if USE_JOIN:
        rows = query("SELECT p.*, u.name FROM posts p JOIN users u ON u.id = p.user_id "
                     "ORDER BY p.id DESC LIMIT 100")
        return [post_json(r, r["name"]) for r in rows]
    rows = query("SELECT * FROM posts ORDER BY id DESC LIMIT 100")
    return [post_json(r, query("SELECT name FROM users WHERE id = ?",
                               (r["user_id"],))[0]["name"]) for r in rows]


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/posts")
def list_posts():
    if not USE_CACHE:
        return jsonify(latest_posts())
    now = time.monotonic()
    if now >= cache["expires"]:
        cache["value"] = json.dumps(latest_posts())
        cache["expires"] = now + CACHE_TTL
    return app.response_class(cache["value"], mimetype="application/json")


@app.get("/posts/<int:post_id>")
def get_post(post_id):
    rows = query("SELECT p.*, u.name FROM posts p JOIN users u ON u.id = p.user_id "
                 "WHERE p.id = ?", (post_id,))
    if not rows:
        return jsonify(error="post not found"), 404
    return jsonify(post_json(rows[0], rows[0]["name"]))


@app.get("/posts/<int:post_id>/comments")
def get_comments(post_id):
    rows = query("SELECT id, post_id AS postId, email, body FROM comments "
                 "WHERE post_id = ?", (post_id,))
    return jsonify([dict(r) for r in rows])


def read_payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    title, body, user_id = data.get("title"), data.get("body"), data.get("userId")
    if not (isinstance(title, str) and title and isinstance(body, str) and body
            and isinstance(user_id, int) and 1 <= user_id <= 100):
        return None
    return user_id, title, body


@app.post("/posts")
def create_post():
    payload = read_payload()
    if payload is None:
        return jsonify(error="userId (1-100), title and body are required"), 400
    token = secrets.token_hex(16)
    cur = query("INSERT INTO posts (user_id, title, body, edit_token) VALUES (?,?,?,?)",
                (*payload, token), write=True)
    return jsonify(id=cur.lastrowid, userId=payload[0], title=payload[1],
                   body=payload[2], editToken=token), 201


@app.put("/posts/<int:post_id>")
def update_post(post_id):
    payload = read_payload()
    if payload is None:
        return jsonify(error="userId (1-100), title and body are required"), 400
    token = request.headers.get("X-Edit-Token", "")
    cur = query("UPDATE posts SET user_id=?, title=?, body=? WHERE id=? AND edit_token=?",
                (*payload, post_id, token), write=True)
    if cur.rowcount == 0:
        return jsonify(error="invalid post id or edit token"), 403
    return jsonify(id=post_id, userId=payload[0], title=payload[1], body=payload[2])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, threaded=True)
