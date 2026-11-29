const http = require('node:http');
const { writeFileSync, appendFileSync } = require('node:fs');
const { monitorEventLoopDelay, performance } = require('node:perf_hooks');
const Order = require('../../homework-7/src/orderCalculator');

const port = Number(process.env.API_PORT || 8099);
const workers = 4;
const queueLimit = 12;
const providerDelayMs = 100;
const categories = ['books', 'office', 'outdoors', 'tech'];
const products = Array.from({ length: 120 }, (_, index) => ({
  id: index + 1,
  category: categories[index % categories.length],
  price: 15 + (index % 25) * 2.5,
  weight: 0.2 + (index % 6) * 0.2,
}));
const queue = [];
let active = 0;
let rejected = 0;
let completed = 0;
let peakQueue = 0;

function send(response, status, body, headers = {}) {
  response.writeHead(status, { 'Content-Type': 'application/json', ...headers });
  response.end(JSON.stringify(body));
}

function processQueue() {
  while (active < workers && queue.length) {
    const { order, response } = queue.shift();
    if (response.destroyed) continue;
    active += 1;
    setTimeout(() => {
      send(response, 200, order.calculateTotal());
      active -= 1;
      completed += 1;
      processQueue();
    }, providerDelayMs);
  }
}

async function quote(request, response) {
  const chunks = [];
  let bytes = 0;
  for await (const chunk of request.iterator({ destroyOnReturn: false })) {
    bytes += chunk.length;
    if (bytes > 4096) {
      send(response, 413, { error: 'Request too large' }, { Connection: 'close' });
      return;
    }
    chunks.push(chunk);
  }

  let input;
  try {
    input = JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    send(response, 400, { error: 'Invalid JSON' });
    return;
  }
  const { productId, quantity, distanceKm } = input ?? {};
  const product = Number.isInteger(productId) && products[productId - 1];
  if (!product || !Number.isInteger(quantity) || quantity < 1 || quantity > 20 ||
      !Number.isFinite(distanceKm) || distanceKm < 0 || distanceKm > 500) {
    send(response, 400, { error: 'Invalid product, quantity or distance' });
    return;
  }
  if (queue.length >= queueLimit) {
    rejected += 1;
    send(response, 503, { error: 'Shipping provider is busy' }, { 'Retry-After': '1' });
    return;
  }

  const order = new Order([{ price: product.price, weight: product.weight, quantity }]);
  order.setShipping(distanceKm);
  queue.push({ order, response });
  processQueue();
  peakQueue = Math.max(peakQueue, queue.length);
}

const server = http.createServer(async (request, response) => {
  const url = new URL(request.url, 'http://127.0.0.1');
  if (request.method === 'GET' && url.pathname === '/health') {
    send(response, 200, { status: 'ready' });
  } else if (request.method === 'GET' && url.pathname === '/products') {
    const category = url.searchParams.get('category') ?? '';
    const minId = Number(url.searchParams.get('minId') ?? '1');
    const matches = products.filter((product) => product.id >= minId &&
      (!category || product.category === category));
    send(response, 200, { items: matches.slice(0, 8) });
  } else if (request.method === 'GET' && /^\/products\/\d+$/.test(url.pathname)) {
    const product = products[Number(url.pathname.split('/').at(-1)) - 1];
    if (product) send(response, 200, product);
    else send(response, 404, { error: 'Product not found' });
  } else if (request.method === 'POST' && url.pathname === '/quotes') {
    try {
      await quote(request, response);
    } catch {
      if (!response.destroyed && !response.headersSent) {
        send(response, 400, { error: 'Could not read request' });
      }
    }
  } else {
    send(response, 404, { error: 'Route not found' });
  }
});

if (process.env.METRICS_FILE) {
  const file = process.env.METRICS_FILE;
  const eventLoop = monitorEventLoopDelay({ resolution: 10 });
  eventLoop.enable();
  let previousCpu = process.cpuUsage();
  let previousTime = performance.now();
  writeFileSync(file, 'timestamp,cpuPercent,rssMiB,eventLoopP95Ms,active,peakQueue,completed,rejected\n');
  setInterval(() => {
    const now = performance.now();
    const cpu = process.cpuUsage(previousCpu);
    previousCpu = process.cpuUsage();
    const cpuPercent = (cpu.user + cpu.system) / (now - previousTime) / 10;
    previousTime = now;
    const memory = process.memoryUsage().rss / 1024 ** 2;
    const loopP95 = eventLoop.percentile(95) / 1e6;
    const values = [Date.now(), cpuPercent.toFixed(2), memory.toFixed(2), loopP95.toFixed(2),
      active, peakQueue, completed, rejected];
    appendFileSync(file, `${values.join(',')}\n`);
    peakQueue = queue.length;
    eventLoop.reset();
  }, 1000).unref();
}

server.listen(port, '127.0.0.1', () => console.log(`API lista en http://127.0.0.1:${port}`));
