const { readFileSync, writeFileSync } = require('node:fs');
const { join, resolve } = require('node:path');

const root = join(__dirname, '..');
const quotes = 'POST /quotes';
const scenarios = ['load', 'stress', 'spike'];

function csv(file) {
  const source = readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
  const rows = [];
  let row = [];
  let field = '';
  let quoted = false;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (char === '"') {
      if (quoted && source[index + 1] === '"') { field += '"'; index += 1; }
      else quoted = !quoted;
    } else if (!quoted && char === ',') {
      row.push(field);
      field = '';
    } else if (!quoted && char === '\n') {
      rows.push([...row, field]);
      row = [];
      field = '';
    } else if (quoted || char !== '\r') {
      field += char;
    }
  }
  if (quoted) throw new Error(`Incomplete quoted field in ${file}`);
  if (field || row.length) rows.push([...row, field]);
  const headers = rows.shift();
  return rows.map((values, index) => {
    if (values.length !== headers.length) throw new Error(`CSV column mismatch in ${file} at row ${index + 2}`);
    return Object.fromEntries(headers.map((header, column) => [header, values[column]]));
  });
}

const mean = (values) => values.reduce((sum, value) => sum + value, 0) / values.length;
const round = (value) => Number.isFinite(value) ? Number(value.toFixed(2)) : null;

function percentile(values, fraction) {
  const ordered = [...values].sort((left, right) => left - right);
  return ordered[Math.ceil(ordered.length * fraction) - 1];
}

function stats(samples, seconds) {
  const durations = samples.map(({ ms }) => ms);
  const passed = samples.filter((sample) => sample.success);
  const passedMs = passed.map(({ ms }) => ms);
  const errors = samples.length - passed.length;
  const average = mean(durations);
  return {
    requests: samples.length, errors, errorPercent: round(100 * errors / samples.length),
    rps: round(samples.length / seconds), successfulRps: round(passed.length / seconds),
    meanMs: round(average), p95Ms: percentile(durations, 0.95) ?? null,
    p95SuccessfulMs: percentile(passedMs, 0.95) ?? null,
    deviationMs: round(Math.sqrt(mean(durations.map((value) => (value - average) ** 2)))),
    peakUsers: samples.length ? Math.max(...samples.map(({ threads }) => threads)) : 0,
  };
}

function counts(samples) {
  const output = {};
  for (const { code } of samples) output[code] = (output[code] ?? 0) + 1;
  return output;
}

function analyze(directory, name) {
  const samples = csv(join(directory, `${name}_test_results.jtl`)).map((row) => ({
    timestamp: Number(row.timeStamp), ms: Number(row.elapsed), label: row.label,
    code: row.responseCode, success: row.success === 'true', threads: Number(row.allThreads),
  }));
  const start = Math.min(...samples.map(({ timestamp }) => timestamp));
  for (const sample of samples) sample.second = (sample.timestamp - start) / 1000;
  const end = Math.max(...samples.map(({ second, ms }) => second + ms / 1000));
  const labels = [...new Set(samples.map(({ label }) => label))];
  const metrics = csv(join(directory, `${name}_server_metrics.csv`)).map((row) => ({
    ...Object.fromEntries(Object.entries(row).map(([key, value]) => [key, Number(value)])),
    second: round((Number(row.timestamp) - start) / 1000),
  })).filter(({ second }) => second >= 0 && second < end + 1);
  const metadata = JSON.parse(readFileSync(join(directory, `${name}_run.json`), 'utf8'));

  function window(from, to) {
    const sample = samples.filter(({ second }) => second >= from && second < to);
    const quote = sample.filter(({ label }) => label === quotes);
    const server = metrics.filter(({ second }) => second >= from && second < to);
    return { from, to: round(to), ...stats(sample, to - from), quote: stats(quote, to - from),
      statusCodes: counts(sample), peakQueue: Math.max(0, ...server.map(({ peakQueue }) => peakQueue)) };
  }

  const summary = {
    durationSeconds: round(end), ...stats(samples, end), statusCodes: counts(samples),
    endpoint: Object.fromEntries(labels.map((label) => [label, stats(samples.filter((s) => s.label === label), end)])),
    server: Object.fromEntries(['cpuPercent', 'rssMiB', 'eventLoopP95Ms', 'peakQueue'].map((key) =>
      [key, Math.max(0, ...metrics.map((row) => row[key]))])),
  };
  const jmeter = JSON.parse(readFileSync(join(directory, `${name}_test_report`, 'statistics.json'), 'utf8'));
  for (const [label, aggregate] of Object.entries({ ...summary.endpoint, Total: summary })) {
    if (jmeter[label].sampleCount !== aggregate.requests || jmeter[label].errorCount !== aggregate.errors ||
        Math.abs(jmeter[label].meanResTime - aggregate.meanMs) > 0.011) {
      throw new Error(`JTL and JMeter dashboard disagree for ${name}: ${label}`);
    }
  }
  if (name === 'load') summary.steady = window(8, Math.min(38, end));
  if (name === 'stress') {
    summary.stages = [[12, 3, 17], [60, 21, 35], [160, 39, 53], [300, 57, 71]]
      .filter(([, from]) => from < end)
      .map(([scheduledUsers, from, to]) => ({ scheduledUsers, ...window(from, Math.min(to, end)) }));
    const firstError = samples.find(({ success }) => !success);
    summary.firstError = firstError ? { second: round(firstError.second), users: firstError.threads,
      code: firstError.code, label: firstError.label } : null;
    summary.cutoff = metadata.cutoff ?? null;
  }
  if (name === 'spike') {
    const startSpike = samples.find(({ label }) => label === 'GET /products (spike entry)').second;
    const lastSpike = Math.max(...samples.filter(({ threads }) => threads > 12).map(({ second }) => second));
    const endSpike = Math.ceil(lastSpike);
    summary.base = window(5, 17);
    summary.spike = window(startSpike, endSpike);
    summary.after = window(endSpike, end);
    summary.recovery = [];
    for (let from = endSpike; from + 3 <= end && summary.recovery.length < 6; from += 3) {
      const observation = window(from, from + 3);
      const passes = observation.errorPercent < 1 && observation.successfulRps >= 30 &&
        observation.quote.p95SuccessfulMs !== null && observation.quote.p95SuccessfulMs < 200;
      summary.recovery.push({ ...observation, passes });
    }
    const recoveredIndex = summary.recovery.findIndex((observation, index) =>
      index > 0 && observation.passes && summary.recovery[index - 1].passes);
    summary.recoverySeconds = recoveredIndex < 0 ? null : summary.recovery[recoveredIndex].to - endSpike;
  }
  return { summary, windows: Array.from({ length: Math.ceil(end) }, (_, index) => window(index, index + 1)),
    metrics, metadata };
}

function chart(title, end, series) {
  const width = 780;
  const height = 180;
  const left = 48;
  const right = width - 22;
  const top = 14;
  const bottom = height - 28;
  const maximum = Math.max(1, ...series.flatMap(({ data }) => data.map(([, value]) => value ?? 0)));
  const x = (second) => left + (right - left) * second / end;
  const y = (value) => bottom - (bottom - top) * value / maximum;
  const grids = Array.from({ length: 5 }, (_, index) => {
    const value = index * maximum / 4;
    return `<path d="M${left},${y(value)}H${right}" stroke="#dce4ed"/><text x="${left - 6}" y="${y(value) + 4}" text-anchor="end">${round(value)}</text>`;
  }).join('');
  const ticks = Array.from({ length: 6 }, (_, index) => round(index * end / 5)).map((sec) =>
    `<text x="${x(sec)}" y="${height - 7}" text-anchor="middle">${sec} s</text>`).join('');
  const lines = series.map(({ color, data }) => {
    const coords = data.filter(([, value]) => value !== null).map(([second, value]) =>
      `${x(second).toFixed(1)},${y(value).toFixed(1)}`).join(' ');
    return `<polyline fill="none" stroke="${color}" stroke-width="2.2" points="${coords}"/>`;
  }).join('');
  const legend = series.map(({ label, color }) =>
    `<span><i style="background:${color}"></i>${label}</span>`).join('');
  return `<figure><figcaption>${title}</figcaption><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${title} por segundo">${grids}${ticks}${lines}</svg><div class="legend">${legend}</div></figure>`;
}

function dashboard(data) {
  const blue = '#215ba5';
  const red = '#b3213a';
  const green = '#137b68';
  const title = { load: 'Carga normal', stress: 'Estrés progresivo', spike: 'Pico de tráfico' };
  const sections = Object.entries(data).map(([name, { summary, windows, metrics }]) => {
    const end = Math.ceil(summary.durationSeconds);
    const jtl = (select) => windows.map((window) => [window.from, select(window)]);
    const server = (key) => metrics.filter(({ second }) => second <= end).map((row) => [row.second, row[key]]);
    return `<section id="${name}"><h2>${title[name]}</h2><p>${summary.requests} solicitudes · ${summary.errorPercent}% fallidas · ${summary.peakUsers} usuarios observados. <a href="${name}_test_report/index.html">Reporte de JMeter</a></p><div class="charts">${[
      chart('Latencia de cotización (ms)', end, [
        { label: 'p95 de cotizaciones exitosas', color: blue, data: jtl((w) => w.quote.p95SuccessfulMs) },
      ]),
      chart('Rendimiento (req/s)', end, [
        { label: 'Todas las solicitudes', color: blue, data: jtl((w) => w.rps) },
        { label: 'Cotizaciones exitosas', color: green, data: jtl((w) => w.quote.successfulRps) },
      ]),
      chart('Cola de envíos (solicitudes)', end, [
        { label: 'Máximo de la cola', color: red, data: server('peakQueue') },
        { label: 'Proveedores ocupados al muestrear', color: blue, data: server('active') },
      ]),
      chart('Errores y CPU (%)', end, [
        { label: 'Solicitudes fallidas', color: red, data: jtl((w) => w.errorPercent) },
        { label: 'CPU del proceso (100% = un núcleo)', color: green, data: server('cpuPercent') },
      ]),
      chart('Memoria del proceso (MiB)', end, [{ label: 'RSS', color: blue, data: server('rssMiB') }]),
      chart('Demora del event loop (ms)', end, [{ label: 'p95 por intervalo', color: green, data: server('eventLoopP95Ms') }]),
    ].join('')}</div></section>`;
  }).join('');
  return `<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="data:,"><title>Rendimiento de la API de pedidos</title><style>
  *{box-sizing:border-box}body{margin:0;background:#f0f4f8;color:#152941;font:16px system-ui,sans-serif} main{max-width:1260px;margin:auto;padding:40px 24px}h1{font-size:clamp(30px,5vw,50px);margin:0}h2{font-size:29px;margin:0}p{color:#43556a}nav{display:flex;gap:16px;flex-wrap:wrap}a{color:#194d8c}section{margin-top:36px}.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(440px,100%),1fr));gap:12px}figure{margin:0;padding:15px;background:white;border:1px solid #dce4ed;border-radius:8px}figcaption{font-weight:700}svg{width:100%;display:block}svg text{font-size:13px;fill:#43556a}.legend{display:flex;flex-wrap:wrap;gap:8px 14px;font-size:13px}.legend i{width:12px;height:3px;display:inline-block;vertical-align:middle;margin-right:5px}
  </style><main><h1>Rendimiento de la API de pedidos</h1><p>Resultados de JMeter y telemetría del proceso Node.js alineados por segundo desde la primera solicitud de cada ejecución.</p><nav aria-label="Escenarios"><a href="#load">Carga normal</a><a href="#stress">Estrés progresivo</a><a href="#spike">Pico de tráfico</a></nav>${sections}</main></html>\n`;
}

const directory = resolve(process.argv[2] ?? join(root, 'results'));
const data = Object.fromEntries(scenarios.map((name) => [name, analyze(directory, name)]));
const summary = Object.fromEntries(Object.entries(data).map(([name, result]) => [name, result.summary]));
writeFileSync(join(directory, 'summary.json'), `${JSON.stringify(summary, null, 2)}\n`);
writeFileSync(join(directory, 'monitoring.html'), dashboard(data));
console.log('JTL and JMeter dashboards agree on samples, failures and means for all scenarios.');
