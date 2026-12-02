"""Generate the three JMeter plans (jmeter/load_test.jmx, stress_test.jmx, spike_test.jmx).

The plans share the same samplers, assertions, headers and think-time timers; only the thread-group layout differs.
Only components of core JMeter are used (no plugins), so the plans open in any JMeter 5.x installation. The "stepping"
of the stress test is built from regular thread groups with start-up delays.

Usage (from homework-9/):  python scripts/generate_plans.py
"""

from pathlib import Path
from xml.dom import minidom
from xml.sax.saxutils import escape, quoteattr

JMETER_VERSION = "5.6.3"
OUT_DIR = Path(__file__).resolve().parent.parent / "jmeter"

# ---- layout of the three tests (seconds / threads) ------------------------------------------------------------
LOAD = {"browse_users": 90, "contribute_users": 10, "rampup": 30, "duration": 330}
STRESS = {"steps": 12, "step_users": 165, "step_seconds": 45, "rampup_per_step": 10, "hold_seconds": 90}
SPIKE = {
    "base_users": 50,
    "base_rampup": 10,
    "duration": 240,
    "spike_users": 1500,
    "spike_delay": 60,
    "spike_rampup": 5,
    "spike_duration": 35,
}


# ---- XML building blocks --------------------------------------------------------------------------------------
def attrs(**kwargs):
    return " ".join(f"{key}={quoteattr(str(value))}" for key, value in kwargs.items())


def str_prop(name, value):
    return f'<stringProp name="{name}">{escape(str(value))}</stringProp>'


def bool_prop(name, value):
    return f'<boolProp name="{name}">{str(value).lower()}</boolProp>'


def int_prop(name, value):
    return f'<intProp name="{name}">{value}</intProp>'


def node(element, *children):
    """An element followed by the hashTree holding its children (JMeter's file layout)."""
    return element + "<hashTree>" + "".join(children) + "</hashTree>"


def test_plan(name, comment, *children):
    element = (
        f'<TestPlan guiclass="TestPlanGui" testclass="TestPlan" testname={quoteattr(name)} enabled="true">'
        + str_prop("TestPlan.comments", comment)
        + bool_prop("TestPlan.functional_mode", False)
        + bool_prop("TestPlan.tearDown_on_shutdown", True)
        + bool_prop("TestPlan.serialize_threadgroups", False)
        + '<elementProp name="TestPlan.user_defined_variables" elementType="Arguments" guiclass="ArgumentsPanel" '
        'testclass="Arguments" testname="User Defined Variables" enabled="true">'
        '<collectionProp name="Arguments.arguments"/></elementProp>'
        + str_prop("TestPlan.user_define_classpath", "")
        + "</TestPlan>"
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<jmeterTestPlan version="1.2" properties="5.0" jmeter="{JMETER_VERSION}">'
        + node("", node(element, *children))
        + "</jmeterTestPlan>"
    )


def thread_group(name, users, rampup, duration, delay, *children):
    element = (
        f'<ThreadGroup guiclass="ThreadGroupGui" testclass="ThreadGroup" testname={quoteattr(name)} enabled="true">'
        + str_prop("ThreadGroup.on_sample_error", "continue")
        + '<elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
        'guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller" enabled="true">'
        + bool_prop("LoopController.continue_forever", False)
        + int_prop("LoopController.loops", -1)
        + "</elementProp>"
        + str_prop("ThreadGroup.num_threads", users)
        + str_prop("ThreadGroup.ramp_time", rampup)
        + bool_prop("ThreadGroup.scheduler", True)
        + str_prop("ThreadGroup.duration", duration)
        + str_prop("ThreadGroup.delay", delay)
        + bool_prop("ThreadGroup.same_user_on_next_iteration", True)
        + "</ThreadGroup>"
    )
    return node(element, *children)


def http_defaults():
    element = (
        '<ConfigTestElement guiclass="HttpDefaultsGui" testclass="ConfigTestElement" '
        'testname="HTTP Request Defaults" enabled="true">'
        '<elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" '
        'testclass="Arguments" testname="User Defined Variables" enabled="true">'
        '<collectionProp name="Arguments.arguments"/></elementProp>'
        + str_prop("HTTPSampler.domain", "${__P(host,127.0.0.1)}")
        + str_prop("HTTPSampler.port", "${__P(port,3000)}")
        + str_prop("HTTPSampler.protocol", "${__P(protocol,http)}")
        + str_prop("HTTPSampler.contentEncoding", "")
        + str_prop("HTTPSampler.path", "")
        + str_prop("HTTPSampler.concurrentPool", "6")
        + str_prop("HTTPSampler.connect_timeout", "5000")
        + str_prop("HTTPSampler.response_timeout", "10000")
        + "</ConfigTestElement>"
    )
    return node(element)


def header_manager():
    def header(name, value):
        return f'<elementProp name="" elementType="Header">{str_prop("Header.name", name)}{str_prop("Header.value", value)}</elementProp>'

    element = (
        '<HeaderManager guiclass="HeaderPanel" testclass="HeaderManager" testname="HTTP Header Manager" enabled="true">'
        '<collectionProp name="HeaderManager.headers">'
        + header("Content-Type", "application/json; charset=UTF-8")
        + header("Accept", "application/json")
        + "</collectionProp></HeaderManager>"
    )
    return node(element)


def csv_data_set():
    element = (
        '<CSVDataSet guiclass="TestBeanGUI" testclass="CSVDataSet" testname="CSV Data Set (post_data.csv)" enabled="true">'
        + str_prop("delimiter", ",")
        + str_prop("fileEncoding", "UTF-8")
        + str_prop("filename", "${__P(datadir,../data)}/post_data.csv")
        + bool_prop("ignoreFirstLine", True)
        + bool_prop("quotedData", True)
        + bool_prop("recycle", True)
        + str_prop("shareMode", "shareMode.all")
        + bool_prop("stopThread", False)
        + str_prop("variableNames", "post_id,user_id,title,body")
        + "</CSVDataSet>"
    )
    return node(element)


def think_timer(min_prop="think_min", min_default=1000, range_prop="think_range", range_default=2000):
    element = (
        '<UniformRandomTimer guiclass="UniformRandomTimerGui" testclass="UniformRandomTimer" '
        'testname="Think time (uniform random)" enabled="true">'
        + str_prop("ConstantTimer.delay", f"${{__P({min_prop},{min_default})}}")
        + str_prop("RandomTimer.range", f"${{__P({range_prop},{range_default})}}")
        + "</UniformRandomTimer>"
    )
    return node(element)


def response_assertion(expected_code):
    element = (
        '<ResponseAssertion guiclass="AssertionGui" testclass="ResponseAssertion" '
        f'testname="Status code is {expected_code}" enabled="true">'
        '<collectionProp name="Asserion.test_strings">'
        + str_prop({"200": "49586", "201": "49587"}[expected_code], expected_code)
        + "</collectionProp>"
        + str_prop("Assertion.custom_message", "")
        + str_prop("Assertion.test_field", "Assertion.response_code")
        + bool_prop("Assertion.assume_success", False)
        + int_prop("Assertion.test_type", 8)
        + "</ResponseAssertion>"
    )
    return node(element)


def duration_assertion(default_ms):
    element = (
        '<DurationAssertion guiclass="DurationAssertionGui" testclass="DurationAssertion" '
        'testname="Duration under the latency limit" enabled="true">'
        + str_prop("DurationAssertion.duration", f"${{__P(max_ms,{default_ms})}}")
        + "</DurationAssertion>"
    )
    return node(element)


def json_extractor():
    element = (
        '<JSONPostProcessor guiclass="JSONPostProcessorGui" testclass="JSONPostProcessor" '
        'testname="Correlation: pick a random post id from the list" enabled="true">'
        + str_prop("JSONPostProcessor.referenceNames", "selected_id")
        + str_prop("JSONPostProcessor.jsonPathExprs", "$[*].id")
        + str_prop("JSONPostProcessor.match_numbers", "0")
        + str_prop("JSONPostProcessor.defaultValues", "1")
        + "</JSONPostProcessor>"
    )
    return node(element)


def sampler(name, method, path, expected_code, max_ms, body=None, extractor=False):
    arguments = '<collectionProp name="Arguments.arguments"/>'
    if body is not None:
        arguments = (
            '<collectionProp name="Arguments.arguments"><elementProp name="" elementType="HTTPArgument">'
            + bool_prop("HTTPArgument.always_encode", False)
            + str_prop("Argument.value", body)
            + str_prop("Argument.metadata", "=")
            + "</elementProp></collectionProp>"
        )
    element = (
        f'<HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" testname={quoteattr(name)} enabled="true">'
        + bool_prop("HTTPSampler.postBodyRaw", body is not None)
        + f'<elementProp name="HTTPsampler.Arguments" elementType="Arguments">{arguments}</elementProp>'
        + str_prop("HTTPSampler.domain", "")
        + str_prop("HTTPSampler.port", "")
        + str_prop("HTTPSampler.protocol", "")
        + str_prop("HTTPSampler.contentEncoding", "")
        + str_prop("HTTPSampler.path", path)
        + str_prop("HTTPSampler.method", method)
        + bool_prop("HTTPSampler.follow_redirects", True)
        + bool_prop("HTTPSampler.auto_redirects", False)
        + bool_prop("HTTPSampler.use_keepalive", True)
        + bool_prop("HTTPSampler.DO_MULTIPART_POST", False)
        + str_prop("HTTPSampler.embedded_url_re", "")
        + str_prop("HTTPSampler.connect_timeout", "")
        + str_prop("HTTPSampler.response_timeout", "")
        + "</HTTPSamplerProxy>"
    )
    children = [response_assertion(expected_code), duration_assertion(max_ms)]
    if extractor:
        children.append(json_extractor())
    return node(element, *children)


def throughput_controller(name, percent, *children):
    element = (
        f'<ThroughputController guiclass="ThroughputControllerGui" testclass="ThroughputController" testname={quoteattr(name)} enabled="true">'
        + int_prop("ThroughputController.style", 1)
        + bool_prop("ThroughputController.perThread", False)
        + int_prop("ThroughputController.maxThroughput", 1)
        + "<FloatProperty><name>ThroughputController.percentThroughput</name>"
        + f"<value>{percent}</value><savedValue>0.0</savedValue></FloatProperty>"
        + "</ThroughputController>"
    )
    return node(element, *children)


def once_only_controller(*children):
    element = (
        '<OnceOnlyController guiclass="OnceOnlyControllerGui" testclass="OnceOnlyController" '
        'testname="Once Only: synchronised first request" enabled="true"/>'
    )
    return node(element, *children)


def sync_timer(group_size_prop, default_size, timeout_ms):
    element = (
        '<SyncTimer guiclass="TestBeanGUI" testclass="SyncTimer" '
        'testname="Synchronizing Timer: release the whole spike at once" enabled="true">'
        + str_prop("groupSize", f"${{__P({group_size_prop},{default_size})}}")
        + str_prop("timeoutInMs", timeout_ms)
        + "</SyncTimer>"
    )
    return node(element)


SAVE_CONFIG = (
    '<objProp><name>saveConfig</name><value class="SampleSaveConfiguration">'
    "<time>true</time><latency>true</latency><timestamp>true</timestamp><success>true</success><label>true</label>"
    "<code>true</code><message>true</message><threadName>true</threadName><dataType>true</dataType>"
    "<encoding>false</encoding><assertions>true</assertions><subresults>true</subresults><responseData>false</responseData>"
    "<samplerData>false</samplerData><xml>false</xml><fieldNames>true</fieldNames><responseHeaders>false</responseHeaders>"
    "<requestHeaders>false</requestHeaders><responseDataOnError>false</responseDataOnError>"
    "<saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>"
    "<assertionsResultsToSave>0</assertionsResultsToSave><bytes>true</bytes><sentBytes>true</sentBytes><url>false</url>"
    "<threadCounts>true</threadCounts><idleTime>true</idleTime><connectTime>true</connectTime>"
    "</value></objProp>"
)


def listener(kind):
    if kind == "aggregate":
        gui, name = "StatVisualizer", "Aggregate Report"
    else:
        gui, name = "ViewResultsFullVisualizer", "View Results Tree"
    element = (
        f'<ResultCollector guiclass="{gui}" testclass="ResultCollector" testname="{name}" enabled="true">'
        + bool_prop("ResultCollector.error_logging", kind == "tree")
        + SAVE_CONFIG
        + str_prop("filename", "")
        + "</ResultCollector>"
    )
    return node(element)


# ---- request flows --------------------------------------------------------------------------------------------
POST_BODY = '{"title": "${title}", "body": "${body}", "userId": ${user_id}}'
PUT_BODY = '{"id": ${post_id}, "title": "${title}", "body": "${body}", "userId": ${user_id}}'


def read_flow(max_ms):
    """Browse and read: the list, then one post and its comments (the id is taken from the list response)."""
    return [
        sampler("GET /posts", "GET", "/posts", "200", max_ms, extractor=True),
        sampler("GET /posts/{id}", "GET", "/posts/${selected_id}", "200", max_ms),
        sampler("GET /posts/{id}/comments", "GET", "/posts/${selected_id}/comments", "200", max_ms),
    ]


def write_flow(max_ms):
    """Contribute: create a post and update one (the data comes from the CSV file)."""
    return [
        sampler("POST /posts", "POST", "/posts", "201", max_ms, body=POST_BODY),
        sampler("PUT /posts/{id}", "PUT", "/posts/${post_id}", "200", max_ms, body=PUT_BODY),
    ]


def mixed_flow(max_ms, write_percent=10):
    """Reads every iteration; one iteration in ten also writes (Throughput Controller, percent mode)."""
    return read_flow(max_ms) + [
        throughput_controller(f"{write_percent}% of iterations also write", write_percent, *write_flow(max_ms))
    ]


def shared(*extra):
    return [http_defaults(), header_manager(), *extra, listener("aggregate"), listener("tree")]


# ---- the three plans ------------------------------------------------------------------------------------------
def load_test():
    browse = thread_group(
        "Browse and Read users",
        f"${{__P(browse_users,{LOAD['browse_users']})}}",
        f"${{__P(rampup,{LOAD['rampup']})}}",
        f"${{__P(duration,{LOAD['duration']})}}",
        "0",
        think_timer(),
        *read_flow(500),
    )
    contribute = thread_group(
        "Contribute users",
        f"${{__P(contribute_users,{LOAD['contribute_users']})}}",
        f"${{__P(rampup,{LOAD['rampup']})}}",
        f"${{__P(duration,{LOAD['duration']})}}",
        "0",
        csv_data_set(),
        think_timer(),
        *write_flow(500),
    )
    return test_plan(
        "Load Test",
        "Normal operation: 100 users (90 browse and read, 10 contribute), 30 s ramp-up, 5 min hold, 1-3 s think time.",
        *shared(browse, contribute),
    )


def stress_test():
    s = STRESS
    total = (s["steps"] - 1) * s["step_seconds"] + s["hold_seconds"]
    groups = []
    for step in range(1, s["steps"] + 1):
        delay = (step - 1) * s["step_seconds"]
        groups.append(
            thread_group(
                f"Step {step}: +users (cumulative {step} x step_users)",
                f"${{__P(step_users,{s['step_users']})}}",
                s["rampup_per_step"],
                total - delay,
                delay,
                csv_data_set(),
                think_timer("stress_think_min", 0, "stress_think_range", 100),
                *mixed_flow(2000),
            )
        )
    return test_plan(
        "Stress Test",
        f"Stepping load built from {s['steps']} regular thread groups: +step_users every {s['step_seconds']} s, "
        f"held until {total} s. Core components only.",
        *shared(*groups),
    )


def spike_test():
    s = SPIKE
    base = thread_group(
        "Base load",
        f"${{__P(base_users,{s['base_users']})}}",
        s["base_rampup"],
        f"${{__P(duration,{s['duration']})}}",
        "0",
        csv_data_set(),
        think_timer(),
        *mixed_flow(2000),
    )
    spike = thread_group(
        "Spike load",
        f"${{__P(spike_users,{s['spike_users']})}}",
        s["spike_rampup"],
        s["spike_duration"],
        f"${{__P(spike_delay,{s['spike_delay']})}}",
        csv_data_set(),
        once_only_controller(sync_timer("spike_users", s["spike_users"], 15000), *read_flow(2000)[:1]),
        think_timer("spike_think_min", 100, "spike_think_range", 300),
        *mixed_flow(2000),
    )
    return test_plan(
        "Spike Test",
        "Constant base load plus a sudden burst: all spike threads are released together by a Synchronizing Timer.",
        *shared(base, spike),
    )


def write(name, xml):
    minidom.parseString(xml.encode("utf-8"))  # fails loudly if the XML is not well formed
    pretty = minidom.parseString(xml.encode("utf-8")).toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")
    (OUT_DIR / name).write_text(pretty, encoding="utf-8")
    print(f"wrote jmeter/{name}")


if __name__ == "__main__":
    write("load_test.jmx", load_test())
    write("stress_test.jmx", stress_test())
    write("spike_test.jmx", spike_test())
