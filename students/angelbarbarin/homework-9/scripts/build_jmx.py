"""Genera los tres planes de JMeter (load, stress, spike) y el CSV de datos.

Por qué un generador: los tres planes comparten HTTP Request Defaults, headers, CSV,
asserts y samplers. Generarlos evita diferencias por copiar y pegar en la GUI, y la
prueba de estrés necesita 10 thread groups casi idénticos (escalones de carga sin
plugins). Los .jmx resultantes se abren y editan normalmente en la GUI de JMeter 5.6.x.

Uso:  python scripts/build_jmx.py
"""

from __future__ import annotations

import random
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
JMETER_DIR = ROOT / "jmeter"

# Mezcla de peticiones para estrés y picos (porcentaje de ejecuciones).
STRESS_MIX = [("list", 25.0), ("detail", 40.0), ("comments", 20.0), ("create", 10.0), ("update", 5.0)]
STRESS_STEPS = 10


# --------------------------------------------------------------------------- utilidades XML
class Node:
    def __init__(self, xml: str, children: list[Node] | None = None):
        self.xml = xml
        self.children = children or []

    def render(self, indent: int) -> str:
        pad = "  " * indent
        out = [pad + self.xml.replace("\n", "\n" + pad)]
        if self.children:
            out.append(pad + "<hashTree>")
            out.extend(child.render(indent + 1) for child in self.children)
            out.append(pad + "</hashTree>")
        else:
            out.append(pad + "<hashTree/>")
        return "\n".join(out)


def sp(name: str, value: str) -> str:
    return f'<stringProp name="{name}">{escape(str(value))}</stringProp>'


def bp(name: str, value: bool) -> str:
    return f'<boolProp name="{name}">{"true" if value else "false"}</boolProp>'


def el(tag: str, gui: str, test: str, name: str, *props: str) -> str:
    head = f'<{tag} guiclass="{gui}" testclass="{test}" testname="{escape(name)}" enabled="true"'
    if not props:
        return head + "/>"
    body = "\n".join("  " + p.replace("\n", "\n  ") for p in props)
    return f"{head}>\n{body}\n</{tag}>"


EMPTY_ARGS = ('<elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" '
              'testclass="Arguments" testname="User Defined Variables" enabled="true">\n'
              '  <collectionProp name="Arguments.arguments"/>\n</elementProp>')


# --------------------------------------------------------------------------- elementos
def test_plan(name: str, comment: str, children: list[Node]) -> str:
    plan = Node(el("TestPlan", "TestPlanGui", "TestPlan", name,
                   sp("TestPlan.comments", comment),
                   bp("TestPlan.functional_mode", False),
                   bp("TestPlan.tearDown_on_shutdown", True),
                   bp("TestPlan.serialize_threadgroups", False),
                   '<elementProp name="TestPlan.user_defined_variables" elementType="Arguments" '
                   'guiclass="ArgumentsPanel" '
                   'testclass="Arguments" testname="User Defined Variables" enabled="true">\n'
                   '  <collectionProp name="Arguments.arguments"/>\n</elementProp>',
                   sp("TestPlan.user_define_classpath", "")), children)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3">\n'
            "  <hashTree>\n" + plan.render(2) + "\n  </hashTree>\n</jmeterTestPlan>\n")


def http_defaults() -> Node:
    return Node(el("ConfigTestElement", "HttpDefaultsGui", "ConfigTestElement", "HTTP Request Defaults", EMPTY_ARGS,
                   sp("HTTPSampler.domain", "${__P(host,localhost)}"),
                   sp("HTTPSampler.port", "${__P(port,3000)}"),
                   sp("HTTPSampler.protocol", "${__P(protocol,http)}"),
                   sp("HTTPSampler.contentEncoding", "UTF-8"),
                   sp("HTTPSampler.path", ""),
                   sp("HTTPSampler.implementation", "HttpClient4"),
                   sp("HTTPSampler.connect_timeout", "${__P(connect.timeout,5000)}"),
                   sp("HTTPSampler.response_timeout", "${__P(response.timeout,10000)}")))


def headers() -> Node:
    def header(n: str, v: str) -> str:
        return (f'  <elementProp name="" elementType="Header">\n    {sp("Header.name", n)}\n    '
                f'{sp("Header.value", v)}\n  </elementProp>')
    coll = ('<collectionProp name="HeaderManager.headers">\n' + header("Content-Type",
                                                                       "application/json; charset=UTF-8") +
            "\n" + header("Accept", "application/json") + "\n</collectionProp>")
    return Node(el("HeaderManager", "HeaderPanel", "HeaderManager", "HTTP Header Manager", coll))


def csv_data() -> Node:
    return Node(el("CSVDataSet", "TestBeanGUI", "CSVDataSet", "CSV Data Set Config (data/posts.csv)",
                   sp("delimiter", ","), sp("fileEncoding", "UTF-8"), sp("filename", "data/posts.csv"),
                   bp("ignoreFirstLine", True), bp("quotedData", False), bp("recycle", True),
                   sp("shareMode", "shareMode.all"), bp("stopThread", False),
                   sp("variableNames", "postId,userId,title,body")))


def status_assertion(code: str) -> Node:
    coll = (f'<collectionProp name="Asserion.test_strings">\n  <stringProp '
            f'name="{hash_java(code)}">{code}</stringProp>\n</collectionProp>')
    return Node(el("ResponseAssertion", "AssertionGui", "ResponseAssertion", f"Assert status = {code}", coll,
                   sp("Assertion.custom_message", f"Se esperaba HTTP {code}"),
                   sp("Assertion.test_field", "Assertion.response_code"),
                   bp("Assertion.assume_success", False),
                   '<intProp name="Assertion.test_type">8</intProp>'))


def hash_java(s: str) -> int:
    h = 0
    for ch in s:
        h = (31 * h + ord(ch)) & 0xFFFFFFFF
    return h - (1 << 32) if h >= 1 << 31 else h


def duration_assertion() -> Node:
    return Node(el("DurationAssertion", "DurationAssertionGui", "DurationAssertion",
                   "Duration Assertion (SLA = sla.ms, 500 ms por defecto)",
                   sp("DurationAssertion.duration", "${__P(sla.ms,500)}")))


def think(name: str, delay_ms: int, range_ms: int) -> Node:
    return Node(el("UniformRandomTimer", "UniformRandomTimerGui", "UniformRandomTimer", name,
                   sp("ConstantTimer.delay", str(delay_ms)), sp("RandomTimer.range", str(range_ms))))


def sampler(label: str, method: str, path: str, body: str | None = None, children: list[Node] | None = None) -> Node:
    if body is None:
        args = EMPTY_ARGS
        raw = []
    else:
        args = ('<elementProp name="HTTPsampler.Arguments" elementType="Arguments">\n'
                '  <collectionProp name="Arguments.arguments">\n'
                '    <elementProp name="" elementType="HTTPArgument">\n'
                f'      {bp("HTTPArgument.always_encode", False)}\n'
                f'      {sp("Argument.value", body)}\n'
                f'      {sp("Argument.metadata", "=")}\n'
                "    </elementProp>\n  </collectionProp>\n</elementProp>")
        raw = [bp("HTTPSampler.postBodyRaw", True)]
    xml = el("HTTPSamplerProxy", "HttpTestSampleGui", "HTTPSamplerProxy", label, *raw, args,
             sp("HTTPSampler.domain", ""), sp("HTTPSampler.port", ""), sp("HTTPSampler.protocol", ""),
             sp("HTTPSampler.contentEncoding", "UTF-8"), sp("HTTPSampler.path", path), sp("HTTPSampler.method", method),
             bp("HTTPSampler.follow_redirects", True), bp("HTTPSampler.auto_redirects", False),
             bp("HTTPSampler.use_keepalive", True), bp("HTTPSampler.DO_MULTIPART_POST", False),
             sp("HTTPSampler.embedded_url_re", ""), sp("HTTPSampler.connect_timeout", ""),
             sp("HTTPSampler.response_timeout", ""))
    return Node(xml, children or [])


POST_BODY = '{"title": "${title}", "body": "${body}", "userId": ${userId}}'
PUT_BODY = '{"title": "${title} (editado)", "body": "${body}", "userId": ${userId}}'


def req(kind: str, extra: list[Node] | None = None, put_path: str = "/posts/${postId}") -> Node:
    extra = extra or []
    if kind == "list":
        return sampler("GET /posts", "GET", "/posts", children=[status_assertion("200"), *extra])
    if kind == "detail":
        return sampler("GET /posts/{id}", "GET", "/posts/${postId}", children=[status_assertion("200"), *extra])
    if kind == "comments":
        return sampler("GET /posts/{id}/comments", "GET", "/posts/${postId}/comments",
                       children=[status_assertion("200"), *extra])
    if kind == "create":
        extractor = Node(el("JSONPostProcessor", "JSONPostProcessorGui", "JSONPostProcessor",
                            "JSON Extractor: createdId ($.id)",
                            sp("JSONPostProcessor.referenceNames", "createdId"), sp("JSONPostProcessor.jsonPathExprs",
                                                                                    "$.id"),
                            sp("JSONPostProcessor.match_numbers", "1"), sp("JSONPostProcessor.defaultValues",
                                                                           "NOT_FOUND")))
        return sampler("POST /posts", "POST", "/posts", POST_BODY, [status_assertion("201"), extractor, *extra])
    if kind == "update":
        return sampler("PUT /posts/{id}", "PUT", put_path, PUT_BODY, [status_assertion("200"), *extra])
    raise ValueError(kind)


def loop_controller() -> str:
    return ('<elementProp name="ThreadGroup.main_controller" elementType="LoopController" guiclass="LoopControlPanel" '
            'testclass="LoopController" testname="Loop Controller" enabled="true">\n'
            f'  {bp("LoopController.continue_forever", False)}\n'
            '  <intProp name="LoopController.loops">-1</intProp>\n</elementProp>')


def thread_group(name: str, threads: str, ramp: str, duration: str, delay: str, children: list[Node],
                 comment: str = "") -> Node:
    props = [sp("ThreadGroup.on_sample_error", "continue"), loop_controller(),
             sp("ThreadGroup.num_threads", threads), sp("ThreadGroup.ramp_time", ramp),
             bp("ThreadGroup.scheduler", True), sp("ThreadGroup.duration", duration), sp("ThreadGroup.delay", delay),
             bp("ThreadGroup.same_user_on_next_iteration", True), bp("ThreadGroup.delayedStart", True)]
    if comment:
        props.insert(0, sp("TestPlan.comments", comment))
    return Node(el("ThreadGroup", "ThreadGroupGui", "ThreadGroup", name, *props), children)


def throughput(pct: float, child: Node) -> Node:
    xml = el("ThroughputController", "ThroughputControllerGui", "ThroughputController",
             f"Throughput Controller {pct:g}%",
             '<intProp name="ThroughputController.style">1</intProp>',
             bp("ThroughputController.perThread", False),
             '<intProp name="ThroughputController.maxThroughput">1</intProp>',
             f"<FloatProperty>\n  <name>ThroughputController.percentThroughput</name>\n  <value>{pct:.1f}</value>\n"
             "  <savedValue>0.0</savedValue>\n</FloatProperty>")
    return Node(xml, [child])


# Bloques XML y Groovy que se copian tal cual al .jmx: partirlos cambiaría los planes ya ejecutados.
# pylint: disable=line-too-long
SAVE_CONFIG = """<objProp>
  <name>saveConfig</name>
  <value class="SampleSaveConfiguration">
    <time>true</time><latency>true</latency><timestamp>true</timestamp><success>true</success><label>true</label>
    <code>true</code><message>true</message><threadName>true</threadName><dataType>true</dataType><encoding>false</encoding>
    <assertions>true</assertions><subresults>true</subresults><responseData>false</responseData><samplerData>false</samplerData>
    <xml>false</xml><fieldNames>true</fieldNames><responseHeaders>false</responseHeaders><requestHeaders>false</requestHeaders>
    <responseDataOnError>false</responseDataOnError><saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>
    <assertionsResultsToSave>0</assertionsResultsToSave><bytes>true</bytes><sentBytes>true</sentBytes><url>true</url>
    <threadCounts>true</threadCounts><idleTime>true</idleTime><connectTime>true</connectTime>
  </value>
</objProp>"""


def listeners() -> list[Node]:
    return [
        Node(el("ResultCollector", "StatVisualizer", "ResultCollector", "Aggregate Report",
                bp("ResultCollector.error_logging", False), SAVE_CONFIG, sp("filename", ""))),
        Node(el("ResultCollector", "ViewResultsFullVisualizer", "ResultCollector", "View Results Tree (solo errores)",
                bp("ResultCollector.error_logging", True), SAVE_CONFIG, sp("filename", ""))),
    ]


MONITOR_SCRIPT = r"""// Monitor de tasa de error HTTP por ventana de tiempo + criterio de salida de la prueba de estrés.
// Solo cuenta errores HTTP (código distinto de 2xx o sin respuesta); las violaciones del SLA de
// tiempo (Duration Assertion) se analizan aparte. Se configura con propiedades -J:
//   monitor.window_ms (10000), stress.exit_error_pct (5), stress.exit_windows (3), stress.autostop (true)
long windowMs = Long.parseLong(props.getProperty('monitor.window_ms', '10000'))
double threshold = Double.parseDouble(props.getProperty('stress.exit_error_pct', '5'))
int required = Integer.parseInt(props.getProperty('stress.exit_windows', '3'))
// El parámetro del elemento (autostop=true|false) decide si este plan puede detenerse solo.
boolean autostop = (Parameters ?: '').contains('autostop=true') && props.getProperty('stress.autostop', 'true') == 'true'
boolean httpError = !(sampleResult.getResponseCode() ==~ /2\d\d/)

synchronized (props) {
    long now = System.currentTimeMillis()
    long start = Long.parseLong(props.getProperty('mon.start', String.valueOf(now)))
    long n = Long.parseLong(props.getProperty('mon.n', '0')) + 1
    long err = Long.parseLong(props.getProperty('mon.err', '0')) + (httpError ? 1 : 0)
    if (now - start >= windowMs) {
        double pct = 100.0d * err / n
        int threads = org.apache.jmeter.threads.JMeterContextService.getNumberOfThreads()
        log.info(String.format('[monitor] hilos=%d muestras=%d erroresHTTP=%.2f%%', threads, n, pct))
        int bad = pct > threshold ? Integer.parseInt(props.getProperty('mon.bad', '0')) + 1 : 0
        props.setProperty('mon.bad', String.valueOf(bad))
        if (autostop && bad >= required && props.getProperty('mon.stopped') == null) {
            props.setProperty('mon.stopped', 'true')
            log.warn(String.format('[monitor] Criterio de salida: errores HTTP > %.1f%% durante %d ventanas seguidas con %d hilos. Deteniendo.', threshold, required, threads))
            ctx.getEngine().askThreadsToStop()
        }
        start = now; n = 0; err = 0
    }
    props.setProperty('mon.start', String.valueOf(start))
    props.setProperty('mon.n', String.valueOf(n))
    props.setProperty('mon.err', String.valueOf(err))
}
"""

# pylint: enable=line-too-long


def monitor(autostop: bool) -> Node:
    name = "Monitor: error rate + exit criteria (JSR223)" if autostop else "Monitor: error rate (JSR223, sin auto-stop)"
    return Node(el("JSR223Listener", "TestBeanGUI", "JSR223Listener", name,
                   sp("scriptLanguage", "groovy"), sp("parameters", f"autostop={str(autostop).lower()}"),
                   sp("filename", ""), sp("cacheKey", "true"),
                   sp("script", MONITOR_SCRIPT)))


def mix(put_path: str = "/posts/${postId}") -> list[Node]:
    return [throughput(pct, req(kind, put_path=put_path)) for kind, pct in STRESS_MIX]


# --------------------------------------------------------------------------- planes
def load_plan() -> str:
    put_path = ("/posts/${__groovy((props.get('put.target') ?: 'created') == 'created' ? vars.get('createdId') : "
                "vars.get('postId'))}")
    browse = Node(el("GenericController", "LogicControllerGui", "GenericController",
                     "Journey A - Browse & Read (80%)"), [
        req("list", [think("Think time 1-3 s", 1000, 2000)]),
        req("detail", [think("Think time 2-5 s", 2000, 3000)]),
        Node(el("IfController", "IfControllerPanel", "IfController", "50% abre los comentarios",
                sp("IfController.condition", "${__groovy(Math.random() < 0.5)}"),
                bp("IfController.evaluateAll", False), bp("IfController.useExpression", True)),
             [req("comments", [think("Think time 3-8 s", 3000, 5000)])]),
    ])
    publish = Node(el("GenericController", "LogicControllerGui", "GenericController", "Journey B - Publish (20%)"), [
        req("list", [think("Think time 1-3 s", 1000, 2000)]),
        req("create", [think("Think time (escribir) 3-8 s", 3000, 5000)]),
        req("update", [think("Think time 2-5 s", 2000, 3000)], put_path=put_path),
    ])
    switch = Node(el("SwitchController", "SwitchControllerGui", "SwitchController", "Weighted journey selector (80/20)",
                     sp("SwitchController.value", "${__groovy(Math.random() < 0.8 ? 0 : 1)}")), [browse, publish])
    tg = thread_group("Load - usuarios concurrentes", "${__P(load.users,100)}", "${__P(load.rampup,30)}",
                      "${__P(load.duration,300)}", "0", [duration_assertion(), switch],
                      "Carga normal: 100 usuarios, rampa de 30 s, 5 min con think time realista.")
    return test_plan("Load Test - Posts API",
                     "Prueba de carga. Propiedades: host, port, protocol, load.users, load.rampup, load.duration, "
                     "sla.ms, put.target (created|postId).",
                     [http_defaults(), headers(), csv_data(), tg, *listeners()])


def stress_plan() -> str:
    step = "${__P(stress.step_seconds,45)}"
    hold = "${__P(stress.hold_seconds,60)}"
    groups = []
    for k in range(STRESS_STEPS):
        delay = "0" if k == 0 else f"${{__jexl3({k} * {step})}}"
        duration = f"${{__jexl3(({STRESS_STEPS} - {k}) * {step} + {hold})}}"
        groups.append(thread_group(
            f"Step {k + 1:02d} (+50 users, t={k * 45}s)",
            "${__P(stress.step_users,50)}", "${__P(stress.step_ramp,10)}", duration, delay,
            [think("Pacing 100-300 ms", 100, 200), duration_assertion(), *mix()],
            f"Escalón {k + 1}: arranca en {k} x step_seconds y sigue activo hasta el final (carga acumulada)."))
    return test_plan("Stress Test - Posts API (stepping)",
                     "Prueba de estrés en escalones sin plugins: 10 thread groups de stress.step_users hilos que "
                     "arrancan cada "
                     "stress.step_seconds s y se acumulan (50 -> 500). Se detiene si los errores HTTP superan 5% "
                     "durante 3 ventanas de 10 s.",
                     [http_defaults(), headers(), csv_data(), *groups, monitor(True), *listeners()])


def spike_plan() -> str:
    base = thread_group("Base load (continuous)", "${__P(spike.base_users,50)}", "10", "${__P(spike.duration,180)}",
                        "0",
                        [think("Think time 1-3 s", 1000, 2000), duration_assertion(), *mix()],
                        "Carga base constante durante toda la prueba.")
    sync = Node(el("SyncTimer", "TestBeanGUI", "SyncTimer", "Synchronizing Timer (bloques de 100)",
                   '<intProp name="groupSize">100</intProp>', '<longProp name="timeoutInMs">2000</longProp>'))
    spike = thread_group("Spike load (sudden burst)", "${__P(spike.users,400)}", "0", "${__P(spike.length,30)}",
                         "${__P(spike.start,60)}", [sync, think("Pacing 100-300 ms", 100, 200), duration_assertion(),
                                                    *mix()],
                         "Ráfaga: 400 usuarios de golpe en t=60 s durante 30 s; el Synchronizing Timer los libera en "
                         "bloques de 100.")
    return test_plan("Spike Test - Posts API",
                     "Prueba de picos: carga base de 50 usuarios + ráfaga de 400 usuarios en t=60s durante 30s. Se "
                     "mide la recuperación.",
                     [http_defaults(), headers(), csv_data(), base, spike, monitor(False), *listeners()])


def write_csv(rows: int = 120) -> None:
    rng = random.Random(9)
    words = ("rendimiento carga prueba servidor usuario respuesta latencia cache pool conexion escalar cola "
             "monitoreo sistema endpoint datos consulta pico estres umbral").split()
    lines = ["postId,userId,title,body"]
    for _ in range(rows):
        post_id = rng.randint(1, 100)
        title = " ".join(rng.choice(words) for _ in range(5))
        body = " ".join(rng.choice(words) for _ in range(18))
        lines.append(f"{post_id},{(post_id - 1) // 10 + 1},{title},{body}")
    (JMETER_DIR / "data").mkdir(parents=True, exist_ok=True)
    (JMETER_DIR / "data" / "posts.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    JMETER_DIR.mkdir(exist_ok=True)
    for name, content in (("load_test.jmx", load_plan()), ("stress_test.jmx", stress_plan()), ("spike_test.jmx",
                                                                                               spike_plan())):
        (JMETER_DIR / name).write_text(content, encoding="utf-8")
        print("escrito", JMETER_DIR / name)
    write_csv()
    print("escrito", JMETER_DIR / "data" / "posts.csv")


if __name__ == "__main__":
    main()
