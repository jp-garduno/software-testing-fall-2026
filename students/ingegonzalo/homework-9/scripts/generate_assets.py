#!/usr/bin/env python3
# scripts/generate_assets.py
"""Genera data/posts.csv y los planes jmeter/{load,stress,spike}_test.jmx."""
import csv
import random
from pathlib import Path
from xml.dom import minidom
from xml.sax.saxutils import escape

from config import HOST, LOAD, PORT, PROTOCOL, SPIKE, STRESS

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
JMX = ROOT / "jmeter"


# ---------- helpers XML ----------
def attr(s):
    return escape(str(s), {'"': "&quot;"})


def prop(kind, name, value):
    return f'<{kind} name="{name}">{escape(str(value))}</{kind}>'


def P(name, default):
    """Propiedad JMeter sobreescribible por CLI: -Jname=valor."""
    return "${__P(%s,%s)}" % (name, default)


def node(element, children=()):
    kids = "".join(children)
    return element + (f"<hashTree>{kids}</hashTree>" if kids else "<hashTree/>")


# ---------- elementos JMeter ----------
def test_plan(name, children):
    udv = (
        '<elementProp name="TestPlan.user_defined_variables" elementType="Arguments" '
        'guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables" enabled="true">'
        '<collectionProp name="Arguments.arguments">'
        '<elementProp name="userId" elementType="Argument">'
        '<stringProp name="Argument.name">userId</stringProp>'
        '<stringProp name="Argument.value">1</stringProp>'
        '<stringProp name="Argument.metadata">=</stringProp>'
        "</elementProp></collectionProp></elementProp>"
    )
    el = (
        f'<TestPlan guiclass="TestPlanGui" testclass="TestPlan" testname="{attr(name)}" enabled="true">'
        + prop("boolProp", "TestPlan.functional_mode", "false")
        + prop("boolProp", "TestPlan.serialize_threadgroups", "false")
        + udv
        + "</TestPlan>"
    )
    return (
        '<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3">'
        f"<hashTree>{node(el, children)}</hashTree></jmeterTestPlan>"
    )


def thread_group(name, threads, ramp, duration, delay, children):
    el = (
        f'<ThreadGroup guiclass="ThreadGroupGui" testclass="ThreadGroup" testname="{attr(name)}" enabled="true">'
        + prop("stringProp", "ThreadGroup.on_sample_error", "continue")
        + '<elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
        'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller" enabled="true">'
        + prop("boolProp", "LoopController.continue_forever", "false")
        + prop("intProp", "LoopController.loops", -1)
        + "</elementProp>"
        + prop("stringProp", "ThreadGroup.num_threads", threads)
        + prop("stringProp", "ThreadGroup.ramp_time", ramp)
        + prop("boolProp", "ThreadGroup.scheduler", "true")
        + prop("stringProp", "ThreadGroup.duration", duration)
        + prop("stringProp", "ThreadGroup.delay", delay)
        + prop("boolProp", "ThreadGroup.same_user_on_next_iteration", "true")
        + "</ThreadGroup>"
    )
    return node(el, children)


def http_defaults():
    el = (
        '<ConfigTestElement guiclass="HttpDefaultsGui" testclass="ConfigTestElement" '
        'testname="HTTP Request Defaults" enabled="true">'
        '<elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" '
        'testclass="Arguments" testname="User Defined Variables" enabled="true">'
        '<collectionProp name="Arguments.arguments"/></elementProp>'
        + prop("stringProp", "HTTPSampler.domain", HOST)
        + prop("stringProp", "HTTPSampler.port", PORT)
        + prop("stringProp", "HTTPSampler.protocol", PROTOCOL)
        + prop("stringProp", "HTTPSampler.contentEncoding", "UTF-8")
        + prop("stringProp", "HTTPSampler.path", "")
        + prop("stringProp", "HTTPSampler.connect_timeout", "5000")
        + prop("stringProp", "HTTPSampler.response_timeout", "10000")
        + "</ConfigTestElement>"
    )
    return node(el)


def header_manager():
    def hdr(n, v):
        return (
            '<elementProp name="" elementType="Header">'
            f'<stringProp name="Header.name">{n}</stringProp>'
            f'<stringProp name="Header.value">{v}</stringProp></elementProp>'
        )

    el = (
        '<HeaderManager guiclass="HeaderPanel" testclass="HeaderManager" testname="HTTP Headers" enabled="true">'
        '<collectionProp name="HeaderManager.headers">'
        + hdr("Content-Type", "application/json; charset=UTF-8")
        + hdr("Accept", "application/json")
        + "</collectionProp></HeaderManager>"
    )
    return node(el)


def csv_dataset():
    el = (
        '<CSVDataSet guiclass="TestBeanGUI" testclass="CSVDataSet" testname="CSV Data Set (posts.csv)" enabled="true">'
        + prop("stringProp", "delimiter", ",")
        + prop("stringProp", "fileEncoding", "UTF-8")
        + prop("stringProp", "filename", P("csvFile", "../data/posts.csv"))
        + prop("boolProp", "ignoreFirstLine", "true")
        + prop("boolProp", "quotedData", "false")
        + prop("boolProp", "recycle", "true")
        + prop("stringProp", "shareMode", "shareMode.all")
        + prop("boolProp", "stopThread", "false")
        + prop("stringProp", "variableNames", "postId,title,body")
        + "</CSVDataSet>"
    )
    return node(el)


def dice():
    """Número aleatorio 1-100 por iteración: base de la distribución ponderada."""
    el = (
        '<RandomVariableConfig guiclass="TestBeanGUI" testclass="RandomVariableConfig" '
        'testname="Weighted dice 1-100" enabled="true">'
        + prop("stringProp", "maximumValue", "100")
        + prop("stringProp", "minimumValue", "1")
        + prop("stringProp", "outputFormat", "")
        + prop("boolProp", "perThread", "true")
        + prop("stringProp", "randomSeed", "")
        + prop("stringProp", "variableName", "dice")
        + "</RandomVariableConfig>"
    )
    return node(el)


def think_timer(base, rnd):
    el = (
        f'<UniformRandomTimer guiclass="UniformRandomTimerGui" testclass="UniformRandomTimer" '
        f'testname="Think Time {base}-{base + rnd} ms" enabled="true">'
        + prop("stringProp", "ConstantTimer.delay", base)
        + prop("stringProp", "RandomTimer.range", rnd)
        + "</UniformRandomTimer>"
    )
    return node(el)


def sync_timer(group_size, timeout_ms):
    el = (
        '<SyncTimer guiclass="TestBeanGUI" testclass="SyncTimer" testname="Synchronizing Timer (spike)" enabled="true">'
        + prop("intProp", "groupSize", group_size)
        + prop("longProp", "timeoutInMs", timeout_ms)
        + "</SyncTimer>"
    )
    return node(el)


def response_assertion(code):
    el = (
        f'<ResponseAssertion guiclass="AssertionGui" testclass="ResponseAssertion" testname="Status {code}" enabled="true">'
        '<collectionProp name="Asserion.test_strings">'
        f'<stringProp name="{49586 + int(code) - 200}">{code}</stringProp></collectionProp>'
        + prop("stringProp", "Assertion.custom_message", "")
        + prop("stringProp", "Assertion.test_field", "Assertion.response_code")
        + prop("boolProp", "Assertion.assume_success", "false")
        + prop("intProp", "Assertion.test_type", 8)
        + "</ResponseAssertion>"
    )
    return node(el)


def duration_assertion(max_ms):
    el = (
        '<DurationAssertion guiclass="DurationAssertionGui" testclass="DurationAssertion" '
        'testname="Duration Assertion" enabled="true">'
        + prop("stringProp", "DurationAssertion.duration", P("maxDuration", max_ms))
        + "</DurationAssertion>"
    )
    return node(el)


def json_extractor():
    el = (
        '<JSONPostProcessor guiclass="JSONPostProcessorGui" testclass="JSONPostProcessor" '
        'testname="Extract userId (correlation)" enabled="true">'
        + prop("stringProp", "JSONPostProcessor.referenceNames", "userId")
        + prop("stringProp", "JSONPostProcessor.jsonPathExprs", "$.userId")
        + prop("stringProp", "JSONPostProcessor.match_numbers", "1")
        + prop("stringProp", "JSONPostProcessor.defaultValues", "1")
        + "</JSONPostProcessor>"
    )
    return node(el)


def sampler(name, method, path, body, ok_code, max_ms, extra=()):
    args = '<collectionProp name="Arguments.arguments"/>'
    raw = "false"
    if body is not None:
        raw = "true"
        args = (
            '<collectionProp name="Arguments.arguments"><elementProp name="" elementType="HTTPArgument">'
            + prop("boolProp", "HTTPArgument.always_encode", "false")
            + prop("stringProp", "Argument.value", body)
            + prop("stringProp", "Argument.metadata", "=")
            + "</elementProp></collectionProp>"
        )
    el = (
        f'<HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" testname="{attr(name)}" enabled="true">'
        + prop("boolProp", "HTTPSampler.postBodyRaw", raw)
        + '<elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" '
        f'testclass="Arguments" testname="User Defined Variables" enabled="true">{args}</elementProp>'
        + prop("stringProp", "HTTPSampler.path", path)
        + prop("stringProp", "HTTPSampler.method", method)
        + prop("boolProp", "HTTPSampler.follow_redirects", "true")
        + prop("boolProp", "HTTPSampler.auto_redirects", "false")
        + prop("boolProp", "HTTPSampler.use_keepalive", "true")
        + prop("boolProp", "HTTPSampler.DO_MULTIPART_POST", "false")
        + "</HTTPSamplerProxy>"
    )
    return node(el, [response_assertion(ok_code), duration_assertion(max_ms), *extra])


def if_controller(name, cond, children):
    el = (
        f'<IfController guiclass="IfControllerPanel" testclass="IfController" testname="{attr(name)}" enabled="true">'
        + prop("stringProp", "IfController.condition", cond)
        + prop("boolProp", "IfController.evaluateAll", "false")
        + prop("boolProp", "IfController.useExpression", "true")
        + "</IfController>"
    )
    return node(el, children)


def throughput_controller(name, percent, children):
    el = (
        f'<ThroughputController guiclass="ThroughputControllerGui" testclass="ThroughputController" '
        f'testname="{attr(name)}" enabled="true">'
        + prop("intProp", "ThroughputController.style", 1)
        + prop("boolProp", "ThroughputController.perThread", "false")
        + prop("intProp", "ThroughputController.maxThroughput", 1)
        + f"<FloatProperty><name>ThroughputController.percentThroughput</name>"
        f"<value>{float(percent)}</value><savedValue>0.0</savedValue></FloatProperty>"
        + "</ThroughputController>"
    )
    return node(el, children)


SAVE_CFG = (
    "<time>true</time><latency>true</latency><timestamp>true</timestamp><success>true</success>"
    "<label>true</label><code>true</code><message>true</message><threadName>true</threadName>"
    "<dataType>true</dataType><encoding>false</encoding><assertions>true</assertions>"
    "<subresults>true</subresults><responseData>false</responseData><samplerData>false</samplerData>"
    "<xml>false</xml><fieldNames>true</fieldNames><responseHeaders>false</responseHeaders>"
    "<requestHeaders>false</requestHeaders><responseDataOnError>false</responseDataOnError>"
    "<saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>"
    "<assertionsResultsToSave>0</assertionsResultsToSave><bytes>true</bytes><sentBytes>true</sentBytes>"
    "<url>true</url><threadCounts>true</threadCounts><idleTime>true</idleTime><connectTime>true</connectTime>"
)


def listener(guiclass, name, enabled=True):
    el = (
        f'<ResultCollector guiclass="{guiclass}" testclass="ResultCollector" testname="{attr(name)}" '
        f'enabled="{str(enabled).lower()}">'
        + prop("boolProp", "ResultCollector.error_logging", "false")
        + f'<objProp><name>saveConfig</name><value class="SampleSaveConfiguration">{SAVE_CFG}</value></objProp>'
        + prop("stringProp", "filename", "")
        + "</ResultCollector>"
    )
    return node(el)


def listeners():
    return [
        listener("StatVisualizer", "Aggregate Report"),
        # Desactivado por defecto: consume mucha memoria bajo carga. Actívalo en GUI para depurar.
        listener("ViewResultsFullVisualizer", "View Results Tree", enabled=False),
    ]


# ---------- flujo de usuario ponderado (Opción D) ----------
FLOW = [
    dict(w=25, name="GET /posts (list)", method="GET", path="/posts", body=None, ok="200", write=False, extract=False),
    dict(w=35, name="GET /posts/{id} (detail)", method="GET", path="/posts/${postId}", body=None, ok="200", write=False, extract=True),
    dict(w=20, name="GET /posts/{id}/comments", method="GET", path="/posts/${postId}/comments", body=None, ok="200", write=False, extract=False),
    dict(w=10, name="POST /posts (create)", method="POST", path="/posts",
         body='{"title":"${title}","body":"${body}","userId":${userId}}', ok="201", write=True, extract=False),
    dict(w=10, name="PUT /posts/{id} (update)", method="PUT", path="/posts/${postId}",
         body='{"id":${postId},"title":"${title}","body":"${body}","userId":${userId}}', ok="200", write=True, extract=False),
]


def user_flow(max_ms, write_pct=None):
    children = [csv_dataset(), dice()]
    lo = 0
    for f in FLOW:
        hi = lo + f["w"]
        extra = [json_extractor()] if f["extract"] else []
        s = sampler(f["name"], f["method"], f["path"], f["body"], f["ok"], max_ms, extra)
        if f["write"] and write_pct is not None:
            s = throughput_controller(f"Throughput Controller {write_pct}% (writes)", write_pct, [s])
        cond = f"${{__jexl3(${{dice}} > {lo} && ${{dice}} <= {hi})}}"
        children.append(if_controller(f"{f['w']}% - {f['name']}", cond, [s]))
        lo = hi
    return children


# ---------- planes ----------
def build_load():
    tg = thread_group(
        "Load Users", P("users", LOAD["users"]), P("ramp", LOAD["ramp"]), P("duration", LOAD["duration"]), 0,
        [think_timer(1000, 2000)] + user_flow(LOAD["max_duration_ms"]),
    )
    return test_plan("HW9 - Load Test", [http_defaults(), header_manager(), tg, *listeners()])


def build_stress():
    groups = []
    for i in range(STRESS["steps"]):
        delay = i * STRESS["every"]
        threads = STRESS["initial"] if i == 0 else STRESS["step"]
        total_users = STRESS["initial"] + i * STRESS["step"]
        groups.append(
            thread_group(
                f"Step {i + 1} (+{threads} users, total {total_users})",
                threads, STRESS["ramp"], STRESS["total"] - delay, delay,
                [think_timer(1000, 2000)] + user_flow(STRESS["max_duration_ms"], write_pct=50),
            )
        )
    return test_plan("HW9 - Stress Test", [http_defaults(), header_manager(), *groups, *listeners()])


def build_spike():
    base = thread_group(
        "Base Load", SPIKE["base_users"], 10, SPIKE["total"], 0,
        [think_timer(1000, 2000)] + user_flow(SPIKE["max_duration_ms"]),
    )
    spike = thread_group(
        "Spike Load", SPIKE["spike_users"], 1, SPIKE["spike_duration"], SPIKE["spike_start"],
        [sync_timer(SPIKE["spike_users"], 2000), think_timer(500, 500)] + user_flow(SPIKE["max_duration_ms"]),
    )
    return test_plan("HW9 - Spike Test", [http_defaults(), header_manager(), base, spike, *listeners()])


def save(path, xml):
    path.write_bytes(minidom.parseString(xml).toprettyxml(indent="  ", encoding="UTF-8"))
    print(f"OK  {path.relative_to(ROOT)}")


def write_csv(rows=150):
    random.seed(42)
    DATA.mkdir(exist_ok=True)
    words = ["performance", "latency", "throughput", "cache", "scaling", "load", "stress", "spike", "bottleneck", "queue"]
    with open(DATA / "posts.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["postId", "title", "body"])
        for _ in range(rows):
            w.writerow([random.randint(1, 100), " ".join(random.sample(words, 3)), " ".join(random.choices(words, k=8))])
    print(f"OK  data/posts.csv ({rows} rows)")


if __name__ == "__main__":
    write_csv()
    JMX.mkdir(exist_ok=True)
    save(JMX / "load_test.jmx", build_load())
    save(JMX / "stress_test.jmx", build_stress())
    save(JMX / "spike_test.jmx", build_spike())