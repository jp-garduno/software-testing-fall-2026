// Local replica of https://jsonplaceholder.typicode.com used as the system under test.
// It runs json-server (the software JSONPlaceholder itself is built on) over a snapshot of the real data,
// and, like the real service, "fakes" writes: POST/PUT/PATCH/DELETE answer as if they worked but change nothing,
// so the data (and therefore response times) stay constant for the whole test.
const jsonServer = require("json-server");
const path = require("path");

const PORT = Number(process.env.PORT) || 3000;
const db = require(path.join(__dirname, "db.json")); // passing an object keeps json-server fully in memory

const server = jsonServer.create();
const router = jsonServer.router(db);

server.use(jsonServer.defaults({ logger: false, noCors: false }));
server.use(jsonServer.bodyParser);

server.use((req, res, next) => {
  const fakeId = 101; // what the real service answers for every created resource
  const match = req.path.match(/^\/posts\/(\d+)$/);
  if (req.method === "POST" && req.path === "/posts") {
    return res.status(201).json({ ...req.body, id: fakeId });
  }
  if ((req.method === "PUT" || req.method === "PATCH") && match) {
    return res.status(200).json({ ...req.body, id: Number(match[1]) });
  }
  if (req.method === "DELETE" && match) {
    return res.status(200).json({});
  }
  return next();
});

// Optional (COMPACT=1): send compact JSON instead of the indented JSON json-server produces by default.
if (process.env.COMPACT === "1" || process.env.CACHE === "1") {
  server.set("json spaces", 0);
}

// Optional (CACHE=1): serialise each GET response once and serve it from memory. Used only by the experiment that
// measures what caching would gain; the default behaviour, used by every test in this homework, is unchanged. Safe here
// because the data never changes (writes are faked); a real application would need invalidation.
if (process.env.CACHE === "1") {
  const cache = new Map();
  server.use((req, res, next) => {
    if (req.method !== "GET") return next();
    const hit = cache.get(req.url);
    if (hit) {
      res.setHeader("Content-Type", "application/json; charset=utf-8");
      return res.end(hit);
    }
    res.jsonp = (body) => {
      const text = JSON.stringify(body);
      if (res.statusCode === 200) cache.set(req.url, text);
      res.setHeader("Content-Type", "application/json; charset=utf-8");
      res.end(text);
    };
    return next();
  });
}

server.use(router);

server.listen(PORT, "127.0.0.1", () => {
  console.log(`JSONPlaceholder replica listening on http://127.0.0.1:${PORT}`);
});
