const { spawn, spawnSync } = require('node:child_process');
const { createSocket } = require('node:dgram');
const { existsSync, mkdirSync, readFileSync, writeFileSync } = require('node:fs');
const { cpus, totalmem, release } = require('node:os');
const { join, resolve } = require('node:path');
const { setTimeout: wait } = require('node:timers/promises');

const root = join(__dirname, '..');
const names = ['load', 'stress', 'spike'];
const port = Number(process.env.API_PORT || 8099);
const controlPort = 4469;
const base = `http://127.0.0.1:${port}`;

function exitOf(child) {
  return new Promise((resolveExit, reject) => {
    child.once('error', reject);
    child.once('exit', (code, signal) => resolveExit({ code, signal }));
  });
}

async function smokeApi() {
  const catalog = await fetch(`${base}/products?category=tech&minId=120`);
  const { items } = await catalog.json();
  if (catalog.status !== 200 || items?.[0]?.id !== 120) throw new Error('Catalog smoke check failed');
  const detail = await fetch(`${base}/products/120`);
  if (detail.status !== 200 || (await detail.json()).id !== 120) throw new Error('Detail smoke check failed');
  const quote = await fetch(`${base}/quotes`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ productId: 120, quantity: 2, distanceKm: 20 }) });
  if (quote.status !== 200 || !Number.isFinite((await quote.json()).total)) throw new Error('Quote smoke check failed');
}

function stressCutoff(jtl, previous) {
  if (!existsSync(jtl)) return;
  const lines = readFileSync(jtl, 'utf8').split('\n');
  const headers = lines.shift().trim().split(',');
  const successIndex = headers.indexOf('success');
  if (successIndex < 0) return;
  let latest = 0;
  const windows = new Map();
  for (const line of lines) {
    const fields = line.split(',', successIndex + 1);
    const timestamp = Number(fields[0]);
    const success = fields[successIndex];
    if (!timestamp || !['true', 'false'].includes(success)) continue;
    previous.first ||= timestamp;
    latest = Math.max(latest, timestamp);
    const index = Math.floor((timestamp - previous.first) / 5000);
    const window = windows.get(index) ?? { samples: 0, errors: 0 };
    window.samples += 1;
    window.errors += Number(success === 'false');
    windows.set(index, window);
  }
  const complete = Math.floor((latest - previous.first - 1000) / 5000);
  for (let index = 1; index < complete; index += 1) {
    const rates = [windows.get(index - 1), windows.get(index)].map((window) =>
      window?.samples ? window.errors / window.samples : 0);
    if (rates.every((rate) => rate > 0.05)) return { windowStart: (index - 1) * 5, rates };
  }
}

async function runScenario(name, output, jar, smoke) {
  const metrics = join(output, `${name}_server_metrics.csv`);
  const result = join(output, `${name}_test_results.jtl`);
  const report = join(output, `${name}_test_report`);
  const log = join(output, `${name}_jmeter.log`);
  const metadata = { startedAt: new Date().toISOString(), port, node: process.version,
    os: `${process.platform} ${release()}`, cpu: cpus()[0]?.model, logicalCpus: cpus().length,
    ramGiB: +(totalmem() / 1024 ** 3).toFixed(2), singleHost: true, network: 'IPv4 loopback',
    java: spawnSync('java', ['-version'], { encoding: 'utf8' }).stderr?.split(/\r?\n/)[0],
    jmeter: '5.6.3' };
  const server = spawn(process.execPath, [join(root, 'app', 'server.cjs')], {
    env: { ...process.env, API_PORT: String(port), METRICS_FILE: metrics }, stdio: 'inherit',
  });
  const serverExit = exitOf(server);
  try {
    let ready = false;
    for (let attempt = 0; attempt < 40; attempt += 1) {
      if (server.exitCode !== null) break;
      try { ready = (await fetch(`${base}/health`)).ok; } catch { /* wait for listen */ }
      if (ready) break;
      await wait(100);
    }
    if (!ready) throw new Error('Local API did not become ready');
    await smokeApi();
    const args = ['-Xms256m', '-Xmx1024m', '-jar', jar, '-n', '-t', join(root, 'jmeter', `${name}_test.jmx`),
      '-l', result, '-j', log, '-e', '-o', report, `-Jport=${port}`,
      `-JdataFile=${join(root, 'data', 'journeys.csv')}`, '-Jjmeter.reportgenerator.overall_granularity=1000',
      '-Jjmeter.save.saveservice.autoflush=true', `-Jjmeterengine.nongui.port=${controlPort}`,
      `-Jjmeterengine.nongui.maxport=${controlPort}`];
    if (smoke) args.push('-JloadUsers=2', '-JloadRamp=1', '-JloadDuration=5');
    const jmeter = spawn('java', args, { stdio: 'inherit' });
    const done = exitOf(jmeter);
    const state = {};
    const monitor = name === 'stress' ? setInterval(() => {
      if (metadata.cutoff || jmeter.exitCode !== null) return;
      const cutoff = stressCutoff(result, state);
      if (!cutoff) return;
      const socket = createSocket('udp4');
      socket.send('Shutdown', controlPort, '127.0.0.1', (error) => {
        socket.close();
        if (error) console.error(error);
      });
      metadata.cutoff = { ...cutoff, signalAt: new Date().toISOString() };
      console.log('Stress cutoff: two consecutive 5 s windows above 5% failures.');
    }, 1000) : undefined;
    try {
      const { code } = await done;
      if (code !== 0 || !existsSync(join(report, 'statistics.json')) || !existsSync(result)) {
        throw new Error(`JMeter ${name} failed: inspect ${log}`);
      }
    } finally {
      clearInterval(monitor);
    }
    metadata.finishedAt = new Date().toISOString();
    writeFileSync(join(output, `${name}_run.json`), `${JSON.stringify(metadata, null, 2)}\n`);
  } finally {
    server.kill();
    await serverExit;
  }
}

async function main() {
  const [selected, destination] = process.argv.slice(2);
  const target = selected ?? 'all';
  if (!['all', 'smoke', ...names].includes(target)) throw new Error('Choose all, smoke, load, stress or spike');
  if (!process.env.JMETER_HOME) throw new Error('Set JMETER_HOME to Apache JMeter 5.6.3');
  const jar = resolve(process.env.JMETER_HOME, 'bin', 'ApacheJMeter.jar');
  const output = resolve(destination ?? join(root, 'runs', new Date().toISOString().replaceAll(':', '-')));
  if (existsSync(output)) throw new Error(`Use a new output directory: ${output}`);
  mkdirSync(output, { recursive: true });
  console.log(`Writing results to ${output}`);
  const scenarios = target === 'all' ? names : [target === 'smoke' ? 'load' : target];
  for (const name of scenarios) await runScenario(name, output, jar, target === 'smoke');
}

main().catch((error) => { console.error(error.message); process.exitCode = 1; });
