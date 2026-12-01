const { mkdirSync, writeFileSync } = require('node:fs');
const { join } = require('node:path');

const root = join(__dirname, '..');
const property = (name, fallback) => `\${__P(${name},${fallback})}`;
const variable = (name) => `\${${name}}`;
const escape = (value) => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const prop = (type, name, value) => value === '' ? `<${type}Prop name="${name}"/>` :
  `<${type}Prop name="${name}">${escape(value)}</${type}Prop>`;
const str = (name, value) => prop('string', name, value);
const bool = (name, value) => prop('bool', name, value);
const int = (name, value) => prop('int', name, value);
const collection = (name, values = []) => `<collectionProp name="${name}">${values.join('')}</collectionProp>`;
const element = (name, type, values) => `<elementProp name="${name}" elementType="${type}">${values.join('')}</elementProp>`;
const component = (type, gui, title, values = [], children = [], enabled = true) =>
  `<${type} guiclass="${gui}" testclass="${type}" testname="${escape(title)}" enabled="${enabled}">` +
  `${values.join('')}</${type}><hashTree>${children.join('')}</hashTree>`;

const defaults = component('ConfigTestElement', 'HttpDefaultsGui', 'Loopback HTTP defaults', [
  element('HTTPsampler.Arguments', 'Arguments', [collection('Arguments.arguments')]),
  str('HTTPSampler.domain', '127.0.0.1'), str('HTTPSampler.port', property('port', 8099)),
  str('HTTPSampler.protocol', 'http'), str('HTTPSampler.implementation', 'HttpClient4'),
  str('HTTPSampler.connect_timeout', '2000'), str('HTTPSampler.response_timeout', '2500'),
]);

const data = component('CSVDataSet', 'TestBeanGUI', '120 catalog journeys', [
  str('filename', property('dataFile', '../data/journeys.csv')), str('fileEncoding', 'UTF-8'),
  str('variableNames', ''), str('delimiter', ','), bool('quotedData', false),
  bool('recycle', true), bool('stopThread', false), str('shareMode', 'shareMode.all'),
]);

const status = component('ResponseAssertion', 'AssertionGui', 'HTTP 200', [
  collection('Asserion.test_strings', [str('0', '200')]),
  str('Assertion.test_field', 'Assertion.response_code'), bool('Assertion.assume_success', false),
  int('Assertion.test_type', 8),
]);

const duration = component('DurationAssertion', 'DurationAssertionGui', 'Request guardrail < 500 ms', [
  str('DurationAssertion.duration', '499'),
]);

const think = component('UniformRandomTimer', 'UniformRandomTimerGui', 'Think time 180–320 ms', [
  str('ConstantTimer.delay', property('thinkBase', 180)), str('RandomTimer.range', property('thinkRange', 140)),
]);

const jsonHeader = component('HeaderManager', 'HeaderPanel', 'JSON content type', [
  collection('HeaderManager.headers', [element('', 'Header', [
    str('Header.name', 'Content-Type'), str('Header.value', 'application/json'),
  ])]),
]);

const extract = component('JSONPostProcessor', 'JSONPostProcessorGui', 'Reuse first catalog product ID', [
  str('JSONPostProcessor.referenceNames', 'productId'), str('JSONPostProcessor.jsonPathExprs', '$.items[0].id'),
  str('JSONPostProcessor.match_numbers', '1'), str('JSONPostProcessor.defaultValues', 'missing'),
]);

const sampler = (method, label, path, children, body) =>
  component('HTTPSamplerProxy', 'HttpTestSampleGui', label, [
    element('HTTPsampler.Arguments', 'Arguments', [collection('Arguments.arguments', body ? [
      element('', 'HTTPArgument', [bool('HTTPArgument.always_encode', false),
        str('Argument.value', body), str('Argument.metadata', '=')]),
    ] : [])]),
    bool('HTTPSampler.postBodyRaw', Boolean(body)), str('HTTPSampler.path', path),
    str('HTTPSampler.method', method), bool('HTTPSampler.follow_redirects', false),
    bool('HTTPSampler.use_keepalive', true),
  ], children);

const catalogPath = `/products?category=${variable('category')}&minId=${variable('minId')}`;
const journey = [
  sampler('GET', 'GET /products', catalogPath, [extract, status]),
  sampler('GET', 'GET /products/{id}', `/products/${variable('productId')}`, [think, status]),
  component('ThroughputController', 'ThroughputControllerGui', '30% of journeys request a quote', [
    int('ThroughputController.style', 1), bool('ThroughputController.perThread', false),
    int('ThroughputController.maxThroughput', 1),
    '<FloatProperty><name>ThroughputController.percentThroughput</name><value>30.0</value><savedValue>0.0</savedValue></FloatProperty>',
  ], [sampler('POST', 'POST /quotes', '/quotes', [jsonHeader, think, status],
    `{"productId":${variable('productId')},"quantity":${variable('quantity')},"distanceKm":${variable('distanceKm')}}`)]),
  component('TestAction', 'TestActionGui', 'Pause before the next journey', [
    int('ActionProcessor.action', 1), int('ActionProcessor.target', 0), str('ActionProcessor.duration', '0'),
  ], [think]),
];

const listeners = [
  component('ResultCollector', 'StatVisualizer', 'Aggregate Report (enable for GUI review)', [
    bool('ResultCollector.error_logging', false), str('filename', ''),
  ], [], false),
  component('ResultCollector', 'ViewResultsFullVisualizer', 'View Results Tree (enable for debug only)', [
    bool('ResultCollector.error_logging', false), str('filename', ''),
  ], [], false),
];

const group = (title, users, ramp, seconds, delay = 0, steps = journey) =>
  component('ThreadGroup', 'ThreadGroupGui', title, [
    str('ThreadGroup.on_sample_error', 'continue'),
    element('ThreadGroup.main_controller', 'LoopController', [
      bool('LoopController.continue_forever', false), int('LoopController.loops', -1),
    ]),
    str('ThreadGroup.num_threads', users), str('ThreadGroup.ramp_time', ramp),
    bool('ThreadGroup.scheduler', true), str('ThreadGroup.duration', seconds),
    str('ThreadGroup.delay', delay), bool('ThreadGroup.same_user_on_next_iteration', true),
  ], steps);

const sync = component('SyncTimer', 'TestBeanGUI', 'Release spike users together', [
  int('groupSize', 0), prop('long', 'timeoutInMs', 3000),
]);
const firstRequest = component('OnceOnlyController', 'OnceOnlyControllerGui', 'One synchronized entry per spike user', [], [
  sampler('GET', 'GET /products (spike entry)', catalogPath, [sync, status]),
]);

const scenarios = {
  load: [duration, group('Normal load', property('loadUsers', 12), property('loadRamp', 8), property('loadDuration', 40))],
  stress: [
    group('Stage 1 | 12 total', 12, 2, 72),
    group('Stage 2 | 60 total', 48, 2, 54, 18),
    group('Stage 3 | 160 total', 100, 2, 36, 36),
    group('Stage 4 | 300 total', 140, 2, 18, 54),
  ],
  spike: [group('Base load', 12, 3, 50), group('Traffic burst', 140, 0, 12, 18, [firstRequest, ...journey])],
};

function pretty(xml) {
  let depth = 0;
  return xml.replaceAll('><', '>\u0000<').split('\u0000').map((line) => {
    if (line.startsWith('</')) depth -= 1;
    const indentation = '  '.repeat(depth);
    if (/^<(?![?!/])[^>]*>$/.test(line) && !line.endsWith('/>')) depth += 1;
    return indentation + line;
  }).join('\n');
}

mkdirSync(join(root, 'jmeter'), { recursive: true });
mkdirSync(join(root, 'data'), { recursive: true });
for (const [scenario, children] of Object.entries(scenarios)) {
  const plan = component('TestPlan', 'TestPlanGui', `Order API | ${scenario} test`, [
    bool('TestPlan.serialize_threadgroups', false),
    element('TestPlan.user_defined_variables', 'Arguments', [collection('Arguments.arguments')]),
  ], [defaults, data, ...children, ...listeners]);
  const xml = '<?xml version="1.0" encoding="UTF-8"?>' +
    `<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3"><hashTree>${plan}</hashTree></jmeterTestPlan>`;
  writeFileSync(join(root, 'jmeter', `${scenario}_test.jmx`), `${pretty(xml)}\n`);
}

const categories = ['books', 'office', 'outdoors', 'tech'];
const rows = Array.from({ length: 120 }, (_, index) => {
  const id = (index * 37) % 120 + 1;
  return [categories[(id - 1) % categories.length], id, 1 + index % 5, 5 + index * 3].join(',');
});
writeFileSync(join(root, 'data', 'journeys.csv'), `category,minId,quantity,distanceKm\n${rows.join('\n')}\n`);
