"""Create the SQLite database used by the application under test.

The data set is deterministic (fixed random seed) so that every run starts
from the same state.
"""
import os
import random
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("BLOG_DB", Path(__file__).with_name("blog.db")))
USERS, POSTS, COMMENTS_PER_POST = 100, 10_000, 20
WORDS = ("performance load stress spike latency throughput cache index query "
         "server thread user request response database network test api").split()


def text(rng, n):
    return " ".join(rng.choice(WORDS) for _ in range(n))


def seed(path=DB_PATH, with_index=False):
    path = Path(path)
    for suffix in ("", "-wal", "-shm"):
        Path(str(path) + suffix).unlink(missing_ok=True)
    rng = random.Random(42)
    db = sqlite3.connect(path)
    db.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        CREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
                            title TEXT NOT NULL, body TEXT NOT NULL,
                            edit_token TEXT);
        CREATE TABLE comments (id INTEGER PRIMARY KEY, post_id INTEGER NOT NULL,
                               email TEXT NOT NULL, body TEXT NOT NULL);
    """)
    db.executemany("INSERT INTO users VALUES (?, ?)",
                   [(i, f"User {i}") for i in range(1, USERS + 1)])
    db.executemany("INSERT INTO posts (id, user_id, title, body) VALUES (?,?,?,?)",
                   [(i, rng.randint(1, USERS), text(rng, 6), text(rng, 30))
                    for i in range(1, POSTS + 1)])
    db.executemany("INSERT INTO comments (post_id, email, body) VALUES (?,?,?)",
                   [(p, f"reader{rng.randint(1, 999)}@example.com", text(rng, 20))
                    for p in range(1, POSTS + 1) for _ in range(COMMENTS_PER_POST)])
    if with_index:
        db.execute("CREATE INDEX idx_comments_post ON comments(post_id)")
    db.commit()
    db.close()
    return path


if __name__ == "__main__":
    print(f"Database created at {seed()}")
