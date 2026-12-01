const jsonServer = require('json-server');
const db = require('./db.json');

const port = Number(process.env.PORT) || 3000;
const server = jsonServer.create();

server.use(jsonServer.defaults({ logger: false }));
// Same option the real JSONPlaceholder uses: writes answer as if they worked but never change the data,
// so every test run starts from the same 100 posts and 500 comments.
server.use(jsonServer.router(structuredClone(db), { _isFake: true }));

server.listen(port, () => {
  process.stdout.write(`JSONPlaceholder replica listening on http://localhost:${port}\n`);
});
