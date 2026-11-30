'use strict';
/**
 * API REST local compatible con JSONPlaceholder para las pruebas de rendimiento.
 *
 * - Sin dependencias (solo módulos de Node), así corre igual en Windows, Linux y CI.
 * - Simula una base de datos con un POOL DE CONEXIONES de tamaño fijo y latencia por
 *   consulta. Cuando todas las conexiones están ocupadas, las peticiones esperan en una
 *   cola; si esperan más de DB_QUEUE_TIMEOUT_MS responde 503 (load shedding), igual que
 *   un servidor real con pool agotado. Esto da un punto de quiebre medible.
 * - Escribe métricas del servidor cada segundo (CPU, memoria, cola, pool) en un CSV para
 *   correlacionarlas con los resultados de JMeter.
 *
 * Variables de entorno:
 *   PORT=3000                Puerto HTTP
 *   DB_POOL_SIZE=8           Conexiones simultáneas a la "BD"
 *   DB_QUEUE_TIMEOUT_MS=1000 Espera máxima por una conexión antes de responder 503
 *   DB_LATENCY_SCALE=1       Multiplicador de la latencia de las consultas
 *   CACHE=0|1                Caché en memoria para los GET (recomendación a evaluar)
 *   METRICS_FILE=ruta.csv    Archivo donde se registran las métricas por segundo
 */
const http = require('http');
const fs = require('fs');
const os = require('os');
const { monitorEventLoopDelay } = require('perf_hooks');

const env = (name, def) => (process.env[name] === undefined || process.env[name] === '' ? def : process.env[name]);
const cfg = {
  port: Number(env('PORT', 3000)),
  poolSize: Number(env('DB_POOL_SIZE', 8)),
  queueTimeoutMs: Number(env('DB_QUEUE_TIMEOUT_MS', 1000)),
  latencyScale: Number(env('DB_LATENCY_SCALE', 1)),
  cache: env('CACHE', '0') === '1',
  metricsFile: env('METRICS_FILE', ''),
};

// Latencia base (ms) de cada consulta a la "BD"; se aplica ±30 % de variación aleatoria.
const QUERY_LATENCY_MS = { listPosts: 40, getPost: 12, listComments: 25, createPost: 30, updatePost: 30 };

// ---------------------------------------------------------------------------
// Datos (mismo tamaño que JSONPlaceholder: 100 posts, 500 comentarios)
// ---------------------------------------------------------------------------
let seed = 42;
const rand = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
const WORDS = ('lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore ' +
  'et dolore magna aliqua enim ad minim veniam quis nostrud exercitation ullamco laboris nisi aliquip ex ea ' +
  'commodo consequat duis aute irure in reprehenderit voluptate velit esse cillum fugiat nulla pariatur').split(' ');
const sentence = (n) => Array.from({ length: n }, () => WORDS[Math.floor(rand() * WORDS.length)]).join(' ');

const posts = new Map();
const comments = new Map(); // postId -> [comment]
let nextPostId = 101;
let nextCommentId = 1;
for (let id = 1; id <= 100; id++) {
  posts.set(id, {
    userId: Math.ceil(id / 10),
    id,
    title: sentence(6),
    body: [sentence(9), sentence(8), sentence(9), sentence(7)].join('\n'),
  });
  const list = [];
  for (let c = 0; c < 5; c++) {
    list.push({
      postId: id,
      id: nextCommentId++,
      name: sentence(5),
      email: `user${nextCommentId}@example.com`,
      body: [sentence(8), sentence(9), sentence(8)].join('\n'),
    });
  }
  comments.set(id, list);
}

// ---------------------------------------------------------------------------
// Pool de conexiones simulado
// ---------------------------------------------------------------------------
class PoolTimeoutError extends Error {}
class Pool {
  constructor(size) { this.size = size; this.busy = 0; this.queue = []; }
  acquire(timeoutMs) {
    if (this.busy < this.size) { this.busy++; return Promise.resolve(); }
    return new Promise((resolve, reject) => {
      const waiter = { resolve, timer: null };
      waiter.timer = setTimeout(() => {
        const i = this.queue.indexOf(waiter);
        if (i >= 0) this.queue.splice(i, 1);
        reject(new PoolTimeoutError('db pool timeout'));
      }, timeoutMs);
      this.queue.push(waiter);
    });
  }
  release() {
    const waiter = this.queue.shift();
    if (waiter) { clearTimeout(waiter.timer); waiter.resolve(); } else { this.busy--; }
  }
}
const pool = new Pool(cfg.poolSize);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function query(kind, fn) {
  await pool.acquire(cfg.queueTimeoutMs);
  try {
    const base = QUERY_LATENCY_MS[kind] * cfg.latencyScale;
    await sleep(base * (0.7 + rand() * 0.6));
    return fn();
  } finally {
    pool.release();
  }
}

// ---------------------------------------------------------------------------
// Caché opcional para GET (se invalida con cualquier escritura)
// ---------------------------------------------------------------------------
const cache = new Map();
async function cached(key, kind, fn) {
  if (!cfg.cache) return query(kind, fn);
  if (cache.has(key)) return cache.get(key);
  const value = await query(kind, fn);
  cache.set(key, value);
  return value;
}

// ---------------------------------------------------------------------------
// Métricas
// ---------------------------------------------------------------------------
const win = { requests: 0, s2xx: 0, s4xx: 0, s5xx: 0, s503: 0, latencySum: 0 };
let inflight = 0;
const loopDelay = monitorEventLoopDelay({ resolution: 10 });
loopDelay.enable();

function snapshot() {
  const mem = process.memoryUsage();
  return { inflight, poolBusy: pool.busy, poolSize: pool.size, queueLength: pool.queue.length, cacheEnabled: cfg.cache,
    rssMb: +(mem.rss / 1048576).toFixed(1), heapUsedMb: +(mem.heapUsed / 1048576).toFixed(1) };
}

const cpuTimes = () => os.cpus().reduce((acc, c) => {
  const t = c.times; acc.idle += t.idle; acc.total += t.user + t.nice + t.sys + t.idle + t.irq; return acc;
}, { idle: 0, total: 0 });

if (cfg.metricsFile) {
  fs.writeFileSync(cfg.metricsFile, 'timestamp_ms,requests,rps,ok_2xx,err_4xx,err_5xx,err_503,avg_server_ms,inflight,' +
    'pool_busy,queue_length,process_cpu_pct,system_cpu_pct,rss_mb,heap_used_mb,event_loop_p99_ms\n');
  let lastCpu = process.cpuUsage();
  let lastSys = cpuTimes();
  let lastTick = Date.now();
  setInterval(() => {
    const now = Date.now();
    const secs = (now - lastTick) / 1000;
    const cpu = process.cpuUsage(lastCpu);
    const sys = cpuTimes();
    const procPct = ((cpu.user + cpu.system) / 1000 / (secs * 1000)) * 100 / os.cpus().length;
    const sysPct = 100 * (1 - (sys.idle - lastSys.idle) / Math.max(1, sys.total - lastSys.total));
    const s = snapshot();
    const row = [now, win.requests, (win.requests / secs).toFixed(1), win.s2xx, win.s4xx, win.s5xx, win.s503,
      win.requests ? (win.latencySum / win.requests).toFixed(1) : 0, s.inflight, s.poolBusy, s.queueLength,
      procPct.toFixed(1), sysPct.toFixed(1), s.rssMb, s.heapUsedMb, (loopDelay.percentile(99) / 1e6).toFixed(1)];
    fs.appendFile(cfg.metricsFile, row.join(',') + '\n', () => {});
    Object.keys(win).forEach((k) => { win[k] = 0; });
    loopDelay.reset();
    lastCpu = process.cpuUsage(); lastSys = sys; lastTick = now;
  }, 1000).unref();
}

// ---------------------------------------------------------------------------
// HTTP
// ---------------------------------------------------------------------------
function send(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
  });
  res.end(payload);
}

function readJson(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', (chunk) => { data += chunk; if (data.length > 1e6) req.destroy(); });
    req.on('end', () => { try { resolve(data ? JSON.parse(data) : {}); } catch (e) { reject(e); } });
    req.on('error', reject);
  });
}

async function route(req) {
  const url = new URL(req.url, 'http://localhost');
  const parts = url.pathname.split('/').filter(Boolean);
  const m = req.method;

  if (m === 'GET' && url.pathname === '/health') return [200, { status: 'ok' }];
  if (m === 'GET' && url.pathname === '/metrics') return [200, snapshot()];
  if (parts[0] !== 'posts' || parts.length > 3) return [404, {}];

  const id = parts[1] !== undefined ? Number(parts[1]) : null;
  if (parts.length === 1 && m === 'GET') {
    const userId = url.searchParams.get('userId');
    return [200, await cached(url.pathname + url.search, 'listPosts',
      () => [...posts.values()].filter((p) => !userId || p.userId === Number(userId)))];
  }
  if (parts.length === 1 && m === 'POST') {
    const body = await readJson(req);
    return [201, await query('createPost', () => {
      const post = {
        userId: Number(body.userId) || 1,
        id: nextPostId++,
        title: String(body.title || ''),
        body: String(body.body || ''),
      };
      posts.set(post.id, post);
      comments.set(post.id, []);
      cache.clear();
      return post;
    })];
  }
  if (!Number.isInteger(id)) return [404, {}];
  if (parts.length === 2 && m === 'GET') {
    const post = await cached(url.pathname, 'getPost', () => posts.get(id) || null);
    return post ? [200, post] : [404, {}];
  }
  if (parts.length === 2 && m === 'PUT') {
    const body = await readJson(req);
    const post = await query('updatePost', () => {
      if (!posts.has(id)) return null;
      const updated = {
        userId: Number(body.userId) || posts.get(id).userId,
        id,
        title: String(body.title || ''),
        body: String(body.body || ''),
      };
      posts.set(id, updated);
      cache.clear();
      return updated;
    });
    return post ? [200, post] : [404, {}];
  }
  if (parts.length === 3 && parts[2] === 'comments' && m === 'GET') {
    return [200, await cached(url.pathname, 'listComments', () => comments.get(id) || [])];
  }
  return [404, {}];
}

const server = http.createServer(async (req, res) => {
  const start = Date.now();
  inflight++;
  win.requests++;
  let status = 500;
  try {
    const [code, body] = await route(req);
    status = code;
    send(res, code, body);
  } catch (err) {
    if (err instanceof PoolTimeoutError) {
      status = 503;
      res.setHeader('Retry-After', '1');
      send(res, 503, { error: 'Service Unavailable: database connection pool exhausted' });
    } else if (err instanceof SyntaxError) {
      status = 400;
      send(res, 400, { error: 'Invalid JSON body' });
    } else {
      status = 500;
      send(res, 500, { error: 'Internal Server Error' });
    }
  } finally {
    inflight--;
    win.latencySum += Date.now() - start;
    if (status < 300) win.s2xx++; else if (status < 500) win.s4xx++; else win.s5xx++;
    if (status === 503) win.s503++;
  }
});
server.keepAliveTimeout = 65000;
server.headersTimeout = 66000;
server.maxConnections = 5000;

server.listen(cfg.port, () => {
  console.log(`API escuchando en http://localhost:${cfg.port}  pool=${cfg.poolSize} ` +
    `queueTimeout=${cfg.queueTimeoutMs}ms ` +
    `cache=${cfg.cache ? 'on' : 'off'}${cfg.metricsFile ? ` metrics=${cfg.metricsFile}` : ''}`);
});
const stop = () => server.close(() => process.exit(0));
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
