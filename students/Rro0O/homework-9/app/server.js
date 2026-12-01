// Blog REST API used as the application under test (Option B of homework 9).
// It keeps the JSONPlaceholder routes and stores the data in SQLite (node:sqlite).
//
// OPTIMIZED=0 (default): the baseline. No index on comments.post_id, no response cache.
// OPTIMIZED=1: the same API with that index and an in-memory cache for GET responses.
//
// Run: node app/server.js   (Node 22.13 or newer, no npm packages needed)

const crypto = require('node:crypto');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { monitorEventLoopDelay, performance } = require('node:perf_hooks');
const { DatabaseSync } = require('node:sqlite');

const PORT = Number(process.env.PORT || 3100);
const OPTIMIZED = process.env.OPTIMIZED === '1';
const METRICS_FILE = process.env.METRICS_FILE || '';
const POSTS = 5000;
const COMMENTS_PER_POST = 80;
const PAGE_SIZE = 100;
const SECRET = crypto.randomBytes(32);

const counters = { requests: 0, inFlight: 0, errors: 0, dbMs: 0, cacheHits: 0 };
const cache = new Map();

function createDatabase() {
  const file = path.join(os.tmpdir(), `homework9-blog-${PORT}.sqlite`);
  fs.rmSync(file, { force: true });
  const db = new DatabaseSync(file);
  db.exec(`
    CREATE TABLE posts (id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, body TEXT);
    CREATE TABLE comments (id INTEGER PRIMARY KEY, post_id INTEGER, name TEXT, email TEXT, body TEXT);
  `);
  const insertPost = db.prepare('INSERT INTO posts (user_id, title, body) VALUES (?, ?, ?)');
  const insertComment = db.prepare('INSERT INTO comments (post_id, name, email, body) VALUES (?, ?, ?, ?)');
  const text = 'lorem ipsum dolor sit amet consectetur adipiscing elit ';

  db.exec('BEGIN');
  for (let id = 1; id <= POSTS; id += 1) {
    insertPost.run((id % 100) + 1, `Post number ${id}`, text.repeat(3));
  }
  // Comments are spread across posts, as they would arrive over time.
  for (let i = 0; i < POSTS * COMMENTS_PER_POST; i += 1) {
    insertComment.run((i % POSTS) + 1, `Comment ${i}`, `reader${i % 500}@example.com`, text);
  }
  db.exec('COMMIT');
  if (OPTIMIZED) {
    db.exec('CREATE INDEX idx_comments_post ON comments (post_id)');
  }
  return db;
}

const db = createDatabase();
const statements = {
  list: db.prepare('SELECT id, user_id AS userId, title, body FROM posts ORDER BY id LIMIT ?'),
  post: db.prepare('SELECT id, user_id AS userId, title, body FROM posts WHERE id = ?'),
  comments: db.prepare('SELECT id, post_id AS postId, name, email, body FROM comments WHERE post_id = ?'),
  insert: db.prepare('INSERT INTO posts (user_id, title, body) VALUES (?, ?, ?)'),
  update: db.prepare('UPDATE posts SET title = ?, body = ? WHERE id = ?'),
};

function query(run) {
  const start = performance.now();
  try {
    return run();
  } finally {
    counters.dbMs += performance.now() - start;
  }
}

function sign(userId) {
  const mac = crypto.createHmac('sha256', SECRET).update(String(userId)).digest('hex');
  return `${userId}.${mac}`;
}

function isAuthorized(request) {
  const token = (request.headers.authorization || '').replace('Bearer ', '');
  const [userId] = token.split('.');
  const expected = Buffer.from(sign(userId));
  const received = Buffer.from(token);
  return expected.length === received.length && crypto.timingSafeEqual(expected, received);
}

function send(response, status, payload) {
  if (status >= 400) counters.errors += 1;
  const body = typeof payload === 'string' ? payload : JSON.stringify(payload);
  response.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(body),
  });
  response.end(body);
}

function sendCached(response, key, load) {
  if (OPTIMIZED && cache.has(key)) {
    counters.cacheHits += 1;
    send(response, 200, cache.get(key));
    return;
  }
  const data = query(load);
  if (data === undefined) {
    send(response, 404, { error: 'Not found' });
    return;
  }
  const body = JSON.stringify(data);
  if (OPTIMIZED) cache.set(key, body);
  send(response, 200, body);
}

function readJson(request) {
  return new Promise((resolve, reject) => {
    let raw = '';
    request.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 100000) reject(new Error('Body too large'));
    });
    request.on('end', () => {
      try {
        resolve(JSON.parse(raw || '{}'));
      } catch (error) {
        reject(error);
      }
    });
    request.on('error', reject);
  });
}

async function handleWrite(request, response, url) {
  const data = await readJson(request);
  if (request.method === 'POST' && url === '/login') {
    send(response, 200, { token: sign(Number(data.userId) || 1) });
    return;
  }
  if (!isAuthorized(request)) {
    send(response, 401, { error: 'Missing or invalid token' });
    return;
  }
  const title = String(data.title || 'untitled');
  const body = String(data.body || '');
  if (request.method === 'POST' && url === '/posts') {
    const userId = Number(data.userId) || 1;
    const result = query(() => statements.insert.run(userId, title, body));
    cache.delete('/posts');
    send(response, 201, { id: Number(result.lastInsertRowid), userId, title, body });
    return;
  }
  const match = url.match(/^\/posts\/(\d+)$/);
  if (request.method === 'PUT' && match) {
    const id = Number(match[1]);
    const result = query(() => statements.update.run(title, body, id));
    cache.delete('/posts');
    cache.delete(url);
    send(response, result.changes ? 200 : 404, { id, title, body });
    return;
  }
  send(response, 404, { error: 'Not found' });
}

function handleRead(response, url) {
  if (url === '/health') {
    send(response, 200, { status: 'ok', optimized: OPTIMIZED });
    return;
  }
  if (url === '/posts') {
    sendCached(response, url, () => statements.list.all(PAGE_SIZE));
    return;
  }
  const match = url.match(/^\/posts\/(\d+)(\/comments)?$/);
  if (match) {
    const id = Number(match[1]);
    sendCached(response, url, () => (match[2] ? statements.comments.all(id) : statements.post.get(id)));
    return;
  }
  send(response, 404, { error: 'Not found' });
}

const server = http.createServer((request, response) => {
  counters.requests += 1;
  counters.inFlight += 1;
  response.on('close', () => {
    counters.inFlight -= 1;
  });
  const url = request.url.split('?')[0];
  const fail = (error) => {
    if (!response.headersSent) send(response, 400, { error: error.message });
  };
  try {
    if (request.method === 'GET') {
      handleRead(response, url);
    } else {
      handleWrite(request, response, url).catch(fail);
    }
  } catch (error) {
    fail(error);
  }
});

// Writes one line per second with the resource use of this process.
function startMetrics(file) {
  const lag = monitorEventLoopDelay({ resolution: 10 });
  lag.enable();
  fs.writeFileSync(
    file,
    'timestamp,cpu_pct,rss_mb,heap_mb,loop_lag_p99_ms,requests_per_s,in_flight,errors,db_busy_pct,cache_hits\n',
  );
  let lastCpu = process.cpuUsage();
  let lastTime = performance.now();
  setInterval(() => {
    const now = performance.now();
    const elapsed = now - lastTime;
    const cpu = process.cpuUsage(lastCpu);
    const memory = process.memoryUsage();
    const row = [
      Date.now(),
      ((cpu.user + cpu.system) / 10 / elapsed).toFixed(1),
      (memory.rss / 1048576).toFixed(1),
      (memory.heapUsed / 1048576).toFixed(1),
      (lag.percentile(99) / 1e6).toFixed(1),
      ((counters.requests * 1000) / elapsed).toFixed(1),
      counters.inFlight,
      counters.errors,
      ((counters.dbMs * 100) / elapsed).toFixed(1),
      counters.cacheHits,
    ];
    fs.appendFileSync(file, `${row.join(',')}\n`);
    lastCpu = process.cpuUsage();
    lastTime = now;
    Object.assign(counters, { requests: 0, errors: 0, dbMs: 0, cacheHits: 0 });
    lag.reset();
  }, 1000);
}

server.listen(PORT, () => {
  process.stdout.write(`Blog API on http://localhost:${PORT} (optimized: ${OPTIMIZED})\n`);
  if (METRICS_FILE) startMetrics(METRICS_FILE);
});
