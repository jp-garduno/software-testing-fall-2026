"""Generate the JMeter test plans (.jmx) and the CSV data file.

The three plans share the same user journey, so they are built from one
definition to keep them consistent. Run:  python scripts/generate_test_plans.py
"""
import csv
import random
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "jmeter"

# Default load profile. Every value can be overridden with -J<name>=<value>.
LOAD = dict(users=100, ramp=30, duration=300)
STRESS = dict(step_users=200, steps=12, step_seconds=60, step_ramp=10, hold=60)
SPIKE = dict(base_users=50, spike_users=800, spike_start=60, spike_duration=30,
             duration=210)


def node(element, *children):
    """A JMeter element followed by its hashTree of children."""
    return f"{element}\n<hashTree>\n{''.join(children)}</hashTree>\n"


def tag(cls, gui, name, body=""):
    return (f'<{cls} guiclass="{gui}" testclass="{cls}" testname="{escape(name)}" '
            f'enabled="true">{body}</{cls}>')


def prop(kind, name, value):
    return f'<{kind}Prop name="{name}">{escape(str(value))}</{kind}Prop>'


def s(name, value):
    return prop("string", name, value)


def b(name, value):
    return prop("bool", name, str(value).lower())


def arguments(name, items):
    return (f'<elementProp name="{name}" elementType="Arguments" guiclass="ArgumentsPanel" '
            f'testclass="Arguments" enabled="true"><collectionProp name="Arguments.arguments">'
            f'{items}</collectionProp></elementProp>')


def sampler(name, method, path, children=(), body=None):
    if body is None:
        args, raw = arguments("HTTPsampler.Arguments", ""), ""
    else:
        item = ('<elementProp name="" elementType="HTTPArgument">'
                + b("HTTPArgument.always_encode", False) + s("Argument.value", body)
                + s("Argument.metadata", "=") + "</elementProp>")
        args = ('<elementProp name="HTTPsampler.Arguments" elementType="Arguments">'
                f'<collectionProp name="Arguments.arguments">{item}</collectionProp></elementProp>')
        raw = b("HTTPSampler.postBodyRaw", True)
    props = (raw + args + s("HTTPSampler.path", path) + s("HTTPSampler.method", method)
             + b("HTTPSampler.follow_redirects", True) + b("HTTPSampler.use_keepalive", True))
    return node(tag("HTTPSamplerProxy", "HttpTestSampleGui", name, props), *children)


def status_assertion(code):
    props = ('<collectionProp name="Asserion.test_strings">' + s("code", code)
             + "</collectionProp>" + s("Assertion.test_field", "Assertion.response_code")
             + b("Assertion.assume_success", False) + prop("int", "Assertion.test_type", 8))
    return node(tag("ResponseAssertion", "AssertionGui", f"Status is {code}", props))


def duration_assertion(ms):
    return node(tag("DurationAssertion", "DurationAssertionGui", "Duration under target",
                    s("DurationAssertion.duration", ms)))


def regex(name, var, expression, match=1, default="NOT_FOUND"):
    props = (s("RegexExtractor.useHeaders", "false") + s("RegexExtractor.refname", var)
             + s("RegexExtractor.regex", expression) + s("RegexExtractor.template", "$1$")
             + s("RegexExtractor.default", default)
             + s("RegexExtractor.match_number", match))
    return node(tag("RegexExtractor", "RegexExtractorGui", name, props))


def headers(pairs):
    items = "".join(f'<elementProp name="" elementType="Header">{s("Header.name", k)}'
                    f'{s("Header.value", v)}</elementProp>' for k, v in pairs)
    return node(tag("HeaderManager", "HeaderPanel", "Headers",
                    f'<collectionProp name="HeaderManager.headers">{items}</collectionProp>'))


def percent(name, value, *children):
    props = (prop("int", "ThroughputController.style", 1)
             + b("ThroughputController.perThread", True)
             + prop("int", "ThroughputController.maxThroughput", 1)
             + "<FloatProperty><name>ThroughputController.percentThroughput</name>"
             f"<value>{float(value)}</value><savedValue>0.0</savedValue></FloatProperty>")
    return node(tag("ThroughputController", "ThroughputControllerGui", name, props), *children)


def when(name, expression, *children):
    props = (s("IfController.condition", "${__jexl2(%s)}" % expression)
             + b("IfController.evaluateAll", False) + b("IfController.useExpression", True))
    return node(tag("IfController", "IfControllerPanel", name, props), *children)


def journey(sla_ms=None):
    """Request mix per 100 journeys: list 100, detail 160, comments 80,
    create 40, update 20  ->  25 % / 40 % / 20 % / 10 % / 5 %."""
    def checks(code):
        found = [status_assertion(code)]
        if sla_ms:
            found.append(duration_assertion(sla_ms))
        return found

    body = '{"userId": ${userId}, "title": "${title}", "body": "${body}"}'
    update = body.replace("${title}", "updated ${title}")
    detail = [*checks(200)]
    return "".join([
        sampler("GET /posts", "GET", "/posts", [
            *checks(200),
            # Correlation: pick a random id from the list for the next requests.
            # If the list request fails, fall back to an id from the CSV file so that
            # one failure does not cause two more.
            regex("Extract random post id", "postId", r'"id":\s*(\d+)', match=0,
                  default="${searchPostId}")]),
        sampler("GET /posts/{id}", "GET", "/posts/${postId}", detail),
        percent("60% read a second post", 60,
                sampler("GET /posts/{id}", "GET", "/posts/${searchPostId}", detail)),
        percent("80% read comments", 80,
                sampler("GET /posts/{id}/comments", "GET", "/posts/${postId}/comments",
                        checks(200))),
        percent("40% create a post", 40,
                sampler("POST /posts", "POST", "/posts", [
                    headers([("Content-Type", "application/json")]), *checks(201),
                    regex("Extract new id", "newId", r'"id":\s*(\d+)'),
                    regex("Extract edit token", "editToken",
                          r'"editToken":\s*"([0-9a-f]+)"')], body=body),
                percent("50% of creators edit it", 50, when(
                    "Only if the post was created", '"${newId}" != "NOT_FOUND"',
                    sampler("PUT /posts/{id}", "PUT", "/posts/${newId}", [
                        headers([("Content-Type", "application/json"),
                                 ("X-Edit-Token", "${editToken}")]),
                        *checks(200)], body=update)))),
    ])


def think_time():
    props = s("ConstantTimer.delay", "${__P(think_min,1000)}") \
        + s("RandomTimer.range", "${__P(think_range,2000)}")
    return node(tag("UniformRandomTimer", "UniformRandomTimerGui",
                    "Think time 1-3 s", props))


def thread_group(name, users, ramp, duration, delay, *children):
    loop = ('<elementProp name="ThreadGroup.main_controller" elementType="LoopController" '
            'guiclass="LoopControlPanel" testclass="LoopController" enabled="true">'
            + b("LoopController.continue_forever", False)
            + prop("int", "LoopController.loops", -1) + "</elementProp>")
    props = (s("ThreadGroup.on_sample_error", "continue") + loop
             + s("ThreadGroup.num_threads", users) + s("ThreadGroup.ramp_time", ramp)
             + prop("long", "ThreadGroup.start_time", 0)
             + prop("long", "ThreadGroup.end_time", 0)
             + b("ThreadGroup.scheduler", True) + s("ThreadGroup.duration", duration)
             + s("ThreadGroup.delay", delay))
    return node(tag("ThreadGroup", "ThreadGroupGui", name, props), *children)


def listener(cls_gui, name, errors_only=False):
    flags = "".join(f"<{k}>{v}</{k}>" for k, v in [
        ("time", "true"), ("latency", "true"), ("timestamp", "true"), ("success", "true"),
        ("label", "true"), ("code", "true"), ("message", "true"), ("threadName", "true"),
        ("dataType", "true"), ("assertions", "true"), ("subresults", "true"),
        ("responseData", "false"), ("samplerData", "false"), ("xml", "false"),
        ("fieldNames", "true"), ("responseHeaders", "false"), ("requestHeaders", "false"),
        ("assertionsResultsToSave", "0"), ("bytes", "true"), ("threadCounts", "true")])
    props = (b("ResultCollector.error_logging", errors_only)
             + f'<objProp><name>saveConfig</name><value class="SampleSaveConfiguration">{flags}'
             "</value></objProp>" + s("filename", ""))
    return node(tag("ResultCollector", cls_gui, name, props))


def plan(name, comment, groups):
    shared = [
        node(tag("ConfigTestElement", "HttpDefaultsGui", "HTTP Request Defaults",
                 arguments("HTTPsampler.Arguments", "")
                 + s("HTTPSampler.domain", "${__P(host,127.0.0.1)}")
                 + s("HTTPSampler.port", "${__P(port,8000)}")
                 + s("HTTPSampler.protocol", "http")
                 + s("HTTPSampler.connect_timeout", "2000")
                 + s("HTTPSampler.response_timeout", "5000"))),
        node(tag("CSVDataSet", "TestBeanGUI", "CSV Data Set (posts.csv)",
                 s("delimiter", ",") + s("fileEncoding", "UTF-8")
                 + s("filename", "data/posts.csv") + b("quotedData", False)
                 + b("recycle", True) + s("shareMode", "shareMode.all")
                 + b("stopThread", False)
                 + s("variableNames", "userId,searchPostId,title,body"))),
    ]
    listeners = [
        listener("StatVisualizer", "Aggregate Report"),
        listener("ViewResultsFullVisualizer", "View Results Tree (errors only)", True),
    ]
    test_plan = tag("TestPlan", "TestPlanGui", name,
                    s("TestPlan.comments", comment) + b("TestPlan.functional_mode", False)
                    + b("TestPlan.serialize_threadgroups", False)
                    + arguments("TestPlan.user_defined_variables", "")
                    + s("TestPlan.user_define_classpath", ""))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<jmeterTestPlan version="1.2" properties="2.8">\n<hashTree>\n'
            + node(test_plan, *shared, *groups, *listeners)
            + "</hashTree>\n</jmeterTestPlan>\n")


def p(name, default):
    return "${__P(%s,%s)}" % (name, default)


def load_plan():
    group = thread_group("Load - Browse, Read and Write", p("users", LOAD["users"]),
                         p("ramp", LOAD["ramp"]), p("duration", LOAD["duration"]), 0,
                         think_time(), journey(sla_ms="${__P(sla_ms,500)}"))
    return plan("Load Test", "100 users, 30 s ramp-up, 5 minutes.", [group])


def stress_plan():
    c = STRESS
    total = c["steps"] * c["step_seconds"] + c["hold"]
    groups = [thread_group(
        f"Stress step {i + 1:02d} (+{c['step_users']} users at {i * c['step_seconds']} s)",
        p("step_users", c["step_users"]), c["step_ramp"], total - i * c["step_seconds"],
        i * c["step_seconds"], think_time(), journey()) for i in range(c["steps"])]
    return plan("Stress Test", f"+{c['step_users']} users every {c['step_seconds']} s up to "
                f"{c['steps'] * c['step_users']} users. run_tests.py stops the run when the "
                "error rate stays above 5%.", groups)


def spike_plan():
    c = SPIKE
    base = thread_group("Base load (whole test)", p("base_users", c["base_users"]), 15,
                        p("duration", c["duration"]), 0, think_time(), journey())
    sync = node(tag("SyncTimer", "TestBeanGUI", "Release all spike users together",
                    prop("int", "groupSize", 0)
                    + prop("long", "timeoutInMs", 10000)))
    gate = node(tag("OnceOnlyController", "OnceOnlyControllerGui", "Synchronized start"),
                sampler("Spike gate GET /health", "GET", "/health",
                        [sync, status_assertion(200)]))
    spike = thread_group("Spike load (sudden burst)", p("spike_users", c["spike_users"]), 1,
                         p("spike_duration", c["spike_duration"]),
                         p("spike_start", c["spike_start"]),
                         gate, think_time(), journey())
    return plan("Spike Test", "50 base users; +800 users at 60 s for 30 s.", [base, spike])


def capacity_plan():
    """No think time: measures the maximum throughput (used to compare fixes)."""
    group = thread_group("Capacity - closed loop", p("users", 20), 2, p("duration", 40), 0,
                         journey())
    return plan("Capacity Benchmark", "20 users, no think time.", [group])


def write_csv(rows=500):
    rng = random.Random(7)
    words = "alpha beta gamma delta latency cache index query thread socket".split()
    path = OUT / "data" / "posts.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        for i in range(1, rows + 1):
            writer.writerow([rng.randint(1, 100), rng.randint(1, 10_000),
                             f"Post {i} {rng.choice(words)} {rng.choice(words)}",
                             " ".join(rng.choice(words) for _ in range(25))])


if __name__ == "__main__":
    write_csv()
    for filename, build in [("load_test.jmx", load_plan), ("stress_test.jmx", stress_plan),
                            ("spike_test.jmx", spike_plan),
                            ("capacity_benchmark.jmx", capacity_plan)]:
        (OUT / filename).write_text(build(), encoding="utf-8")
        print("wrote", OUT / filename)
