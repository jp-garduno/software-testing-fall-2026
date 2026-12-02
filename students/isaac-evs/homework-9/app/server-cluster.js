// Same replica as server.js, but with several worker processes sharing the port (Node's cluster module).
// Used only for the experiment that measures how much a multi-process server would raise the capacity ceiling.
const cluster = require("cluster");

const WORKERS = Number(process.env.WORKERS) || 4;

if (cluster.isPrimary) {
  for (let i = 0; i < WORKERS; i += 1) cluster.fork();
  console.log(
    `cluster primary ${process.pid} started ${WORKERS} workers on port ${process.env.PORT || 3000}`,
  );
  cluster.on("exit", (worker) =>
    console.log(`worker ${worker.process.pid} exited`),
  );
} else {
  require("./server.js");
}
