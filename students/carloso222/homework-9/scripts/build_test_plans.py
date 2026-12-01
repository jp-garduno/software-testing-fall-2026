"""Build the three JMeter test plans of Homework 9 (jmeter/*.jmx).

The load, stress and spike plans exercise the same user journey against
JSONPlaceholder, so it is defined once here and written into each plan with
the thread groups, think times and listeners that plan needs. The output is a
regular JMeter 5.6 .jmx file: open it in the JMeter GUI to inspect or edit it
(edits made in the GUI are lost if this script is run again).

Only core JMeter elements are used - no plugins - so the plans run on a plain
JMeter download.

Usage:
    python scripts/build_test_plans.py
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

HOMEWORK_DIR = Path(__file__).resolve().parent.parent
JMETER_DIR = HOMEWORK_DIR / "jmeter"
JMETER_VERSION = "5.6.3"

# Think time before each step of the journey, in milliseconds: (minimum, random range).
# A Uniform Random Timer waits minimum + random(0..range). The load test uses
# these values as they are; the stress and spike plans scale them down.
THINK_TIMES = {
    "list": (1000, 2000),  # 1-3 s: user arrives / comes back to the list
    "detail": (2000, 2000),  # 2-4 s: scans the list before opening a post
    "comments": (1000, 2000),  # 1-3 s: reads the post before opening the comments
    "create": (2000, 2000),  # 2-4 s: writes a new post
    "update": (2000, 2000),  # 2-4 s: edits an existing post
}
READER_PCT = 80  # % of sessions that only read; the rest are author sessions
COMMENTS_PCT = 60  # % of reader sessions that also open the comments

STRESS_STEPS = 6
STRESS_STEP_SECONDS = 60
STRESS_FINAL_HOLD_SECONDS = 120


# --------------------------------------------------------------------------- #
# Minimal JMX model: an element, its properties and its children (hashTree)    #
# --------------------------------------------------------------------------- #
@dataclass
class Node:
    """A JMeter test element with its child elements."""

    tag: str
    guiclass: str
    testclass: str
    name: str
    props: list = field(default_factory=list)
    children: list = field(default_factory=list)


def string_prop(name, value):
    """<stringProp>."""
    prop = ET.Element("stringProp", name=name)
    prop.text = str(value)
    return prop


def bool_prop(name, value):
    """<boolProp>."""
    prop = ET.Element("boolProp", name=name)
    prop.text = "true" if value else "false"
    return prop


def int_prop(name, value):
    """<intProp>."""
    prop = ET.Element("intProp", name=name)
    prop.text = str(value)
    return prop


def long_prop(name, value):
    """<longProp>."""
    prop = ET.Element("longProp", name=name)
    prop.text = str(value)
    return prop


def comment(text):
    """The comment shown in the "Comments" field of any element."""
    return string_prop("TestPlan.comments", text)


def arguments(name, elements=None, **attrs):
    """An <elementProp> of type Arguments (variables, parameters or a raw body)."""
    prop = ET.Element("elementProp", name=name, elementType="Arguments", **attrs)
    collection = ET.SubElement(prop, "collectionProp", name="Arguments.arguments")
    for element in elements or []:
        collection.append(element)
    return prop


def variable(name, value, description=""):
    """One user-defined variable."""
    prop = ET.Element("elementProp", name=name, elementType="Argument")
    prop.append(string_prop("Argument.name", name))
    prop.append(string_prop("Argument.value", value))
    prop.append(string_prop("Argument.metadata", "="))
    if description:
        prop.append(string_prop("Argument.desc", description))
    return prop


# --------------------------------------------------------------------------- #
# Config elements                                                              #
# --------------------------------------------------------------------------- #
def http_defaults():
    """HTTP Request Defaults: base URL and timeouts shared by every sampler."""
    return Node(
        "ConfigTestElement",
        "HttpDefaultsGui",
        "ConfigTestElement",
        "HTTP Request Defaults (base URL)",
        [
            comment(
                "Base URL ${protocol}://${host}. Change it with -Jhost=..., -Jport=... and -Jprotocol=... "
                "(e.g. the local mock: -Jhost=localhost -Jport=8080 -Jprotocol=http)."
            ),
            arguments(
                "HTTPsampler.Arguments",
                guiclass="HTTPArgumentsPanel",
                testclass="Arguments",
                testname="User Defined Variables",
                enabled="true",
            ),
            string_prop("HTTPSampler.domain", "${host}"),
            string_prop("HTTPSampler.port", "${port}"),
            string_prop("HTTPSampler.protocol", "${protocol}"),
            string_prop("HTTPSampler.contentEncoding", "UTF-8"),
            string_prop("HTTPSampler.path", ""),
            string_prop("HTTPSampler.implementation", "HttpClient4"),
            string_prop("HTTPSampler.connect_timeout", "5000"),
            string_prop("HTTPSampler.response_timeout", "10000"),
        ],
    )


def header_manager():
    """HTTP Header Manager: JSON in and out, and an honest User-Agent."""
    headers = [
        ("Content-Type", "application/json; charset=UTF-8"),
        ("Accept", "application/json"),
        ("User-Agent", "ITESO-SoftwareTesting-HW9/1.0 (Apache JMeter)"),
    ]
    collection = ET.Element("collectionProp", name="HeaderManager.headers")
    for header_name, header_value in headers:
        header = ET.SubElement(collection, "elementProp", name="", elementType="Header")
        header.append(string_prop("Header.name", header_name))
        header.append(string_prop("Header.value", header_value))
    return Node(
        "HeaderManager",
        "HeaderPanel",
        "HeaderManager",
        "HTTP Header Manager",
        [collection],
    )


def csv_data_set():
    """CSV Data Set Config: one author row (post to edit, owner, title, body) per iteration."""
    return Node(
        "CSVDataSet",
        "TestBeanGUI",
        "CSVDataSet",
        "CSV Data Set Config (data/posts.csv)",
        [
            comment(
                "200 rows generated by scripts/generate_test_data.py. Shared by all threads: each iteration "
                "takes the next row; the file is recycled at EOF."
            ),
            string_prop("delimiter", ","),
            string_prop("fileEncoding", "UTF-8"),
            string_prop("filename", "data/posts.csv"),
            bool_prop("ignoreFirstLine", True),
            bool_prop("quotedData", False),
            bool_prop("recycle", True),
            string_prop("shareMode", "shareMode.all"),
            bool_prop("stopThread", False),
            string_prop("variableNames", "editPostId,authorId,title,body"),
        ],
    )


def random_session_roll():
    """Random Variable: a number 1-100 per iteration that picks the session type."""
    return Node(
        "RandomVariableConfig",
        "TestBeanGUI",
        "RandomVariableConfig",
        "Random Variable (sessionRoll 1-100)",
        [
            comment(
                "New value every iteration. Used by the If Controllers for the weighted session mix."
            ),
            string_prop("maximumValue", "100"),
            string_prop("minimumValue", "1"),
            string_prop("outputFormat", ""),
            bool_prop("perThread", True),
            string_prop("randomSeed", ""),
            string_prop("variableName", "sessionRoll"),
        ],
    )


# --------------------------------------------------------------------------- #
# Samplers, timers, assertions, extractors                                     #
# --------------------------------------------------------------------------- #
def think_time(step, scale):
    """Uniform Random Timer for the think time before ``step``."""
    minimum, spread = THINK_TIMES[step]
    minimum, spread = int(minimum * scale), int(spread * scale)
    label = f"Think time {minimum / 1000:g}-{(minimum + spread) / 1000:g} s"
    return Node(
        "UniformRandomTimer",
        "UniformRandomTimerGui",
        "UniformRandomTimer",
        label,
        [
            string_prop("ConstantTimer.delay", minimum),
            string_prop("RandomTimer.range", spread),
        ],
    )


def status_assertion(code):
    """Response Assertion: the response code equals ``code``."""
    collection = ET.Element("collectionProp", name="Asserion.test_strings")
    collection.append(string_prop(str(hash_code(str(code))), code))
    return Node(
        "ResponseAssertion",
        "AssertionGui",
        "ResponseAssertion",
        f"Status code is {code}",
        [
            collection,
            string_prop("Assertion.custom_message", f"Expected HTTP {code}"),
            string_prop("Assertion.test_field", "Assertion.response_code"),
            bool_prop("Assertion.assume_success", False),
            int_prop("Assertion.test_type", 8),  # 8 = Equals
        ],
    )


def json_assertion(name, path, expected):
    """JSON Assertion: the value at ``path`` equals ``expected``."""
    return Node(
        "JSONPathAssertion",
        "JSONPathAssertionGui",
        "JSONPathAssertion",
        name,
        [
            string_prop("JSON_PATH", path),
            string_prop("EXPECTED_VALUE", expected),
            bool_prop("JSONVALIDATION", True),
            bool_prop("EXPECT_NULL", False),
            bool_prop("INVERT", False),
            bool_prop("ISREGEX", False),
        ],
    )


def json_extractor(name, variable_name, path, match, default):
    """JSON Extractor (correlation): store the value at ``path`` in ``variable_name``."""
    return Node(
        "JSONPostProcessor",
        "JSONPostProcessorGui",
        "JSONPostProcessor",
        name,
        [
            string_prop("JSONPostProcessor.referenceNames", variable_name),
            string_prop("JSONPostProcessor.jsonPathExprs", path),
            string_prop("JSONPostProcessor.match_numbers", match),
            string_prop("JSONPostProcessor.defaultValues", default),
        ],
    )


def http_request(label, request, children, body=None, note=""):
    """HTTP Request sampler for ``request`` = (method, path).

    Protocol, host and timeouts come from the HTTP Request Defaults.
    """
    method, path = request
    props = []
    if note:
        props.append(comment(note))
    if body is not None:
        props.append(bool_prop("HTTPSampler.postBodyRaw", True))
        raw = ET.Element("elementProp", name="", elementType="HTTPArgument")
        raw.append(bool_prop("HTTPArgument.always_encode", False))
        raw.append(string_prop("Argument.value", body))
        raw.append(string_prop("Argument.metadata", "="))
        props.append(arguments("HTTPsampler.Arguments", [raw]))
    else:
        props.append(
            arguments(
                "HTTPsampler.Arguments",
                guiclass="HTTPArgumentsPanel",
                testclass="Arguments",
                testname="User Defined Variables",
                enabled="true",
            )
        )
    props += [
        string_prop("HTTPSampler.domain", ""),
        string_prop("HTTPSampler.port", ""),
        string_prop("HTTPSampler.protocol", ""),
        string_prop("HTTPSampler.contentEncoding", ""),
        string_prop("HTTPSampler.path", path),
        string_prop("HTTPSampler.method", method),
        bool_prop("HTTPSampler.follow_redirects", True),
        bool_prop("HTTPSampler.auto_redirects", False),
        bool_prop("HTTPSampler.use_keepalive", True),
        bool_prop("HTTPSampler.DO_MULTIPART_POST", False),
        string_prop("HTTPSampler.embedded_url_re", ""),
        string_prop("HTTPSampler.connect_timeout", ""),
        string_prop("HTTPSampler.response_timeout", ""),
    ]
    return Node(
        "HTTPSamplerProxy",
        "HttpTestSampleGui",
        "HTTPSamplerProxy",
        label,
        props,
        children,
    )


def if_controller(name, condition, children, note):
    """If Controller evaluated as a variable expression."""
    return Node(
        "IfController",
        "IfControllerPanel",
        "IfController",
        name,
        [
            comment(note),
            string_prop("IfController.condition", condition),
            bool_prop("IfController.evaluateAll", False),
            bool_prop("IfController.useExpression", True),
        ],
        children,
    )


def throughput_controller(name, percent, children, note):
    """Throughput Controller in "percent executions" mode, shared by all users."""
    percent_prop = ET.Element("FloatProperty")
    ET.SubElement(percent_prop, "name").text = "ThroughputController.percentThroughput"
    ET.SubElement(percent_prop, "value").text = f"{float(percent)}"
    ET.SubElement(percent_prop, "savedValue").text = "0.0"
    return Node(
        "ThroughputController",
        "ThroughputControllerGui",
        "ThroughputController",
        name,
        [
            comment(note),
            int_prop("ThroughputController.style", 1),  # 1 = percent executions
            bool_prop("ThroughputController.perThread", False),
            int_prop("ThroughputController.maxThroughput", 1),
            percent_prop,
        ],
        children,
    )


def user_journey(scale, suffix=""):
    """The weighted user journey: 80% reader sessions, 20% author sessions.

    ``scale`` multiplies the think times; ``suffix`` is appended to every
    sampler label (the spike plan tells base and burst traffic apart with it).
    """
    reader = [
        http_request(
            f"GET /posts{suffix}",
            ("GET", "/posts"),
            [
                think_time("list", scale),
                status_assertion(200),
                json_assertion(
                    "Body is the full list (last post has id 100)", "$[99].id", "100"
                ),
                json_extractor(
                    "Correlation: pick a random post id from the list",
                    "postId",
                    "$[*].id",
                    "0",
                    "1",
                ),
            ],
            note="Landing page. The JSON Extractor picks one of the returned ids at random (match no. 0).",
        ),
        http_request(
            f"GET /posts/{{id}}{suffix}",
            ("GET", "/posts/${postId}"),
            [
                think_time("detail", scale),
                status_assertion(200),
                json_assertion("Body is the requested post", "$.id", "${postId}"),
            ],
            note="Opens the post chosen from the list response (correlated id).",
        ),
        throughput_controller(
            f"{COMMENTS_PCT}% of readers open the comments",
            COMMENTS_PCT,
            [
                http_request(
                    f"GET /posts/{{id}}/comments{suffix}",
                    ("GET", "/posts/${postId}/comments"),
                    [
                        think_time("comments", scale),
                        status_assertion(200),
                        json_assertion(
                            "Comments belong to the post", "$[0].postId", "${postId}"
                        ),
                    ],
                )
            ],
            note="Percent executions across all users: 60 of every 100 reader sessions reach this step.",
        ),
    ]
    author = [
        http_request(
            f"POST /posts{suffix}",
            ("POST", "/posts"),
            [
                think_time("create", scale),
                status_assertion(201),
                json_assertion(
                    "Created post echoes the title sent", "$.title", "${title}"
                ),
                json_extractor(
                    "Correlation: id of the created post",
                    "createdId",
                    "$.id",
                    "1",
                    "NOT_FOUND",
                ),
            ],
            body='{"title": "${title}", "body": "${body}", "userId": ${authorId}}',
            note=(
                "Title, body and userId come from the CSV row. JSONPlaceholder answers 201 with id 101 but does "
                "not store the post, so the update below edits an existing post from the CSV row instead."
            ),
        ),
        http_request(
            f"PUT /posts/{{id}}{suffix}",
            ("PUT", "/posts/${editPostId}"),
            [
                think_time("update", scale),
                status_assertion(200),
                json_assertion("Updated post keeps its id", "$.id", "${editPostId}"),
            ],
            body=(
                '{"id": ${editPostId}, "title": "${title} (edited)", "body": "${body}", '
                '"userId": ${authorId}}'
            ),
        ),
    ]
    return [
        random_session_roll(),
        if_controller(
            f"Reader session ({READER_PCT}%)",
            f"${{__jexl3(${{sessionRoll}} <= {READER_PCT})}}",
            reader,
            "Browse and read: list, one post and, sometimes, its comments.",
        ),
        if_controller(
            f"Author session ({100 - READER_PCT}%)",
            f"${{__jexl3(${{sessionRoll}} > {READER_PCT})}}",
            author,
            "Write: create a post, then edit one of the author's existing posts.",
        ),
    ]


# --------------------------------------------------------------------------- #
# Thread groups and listeners                                                  #
# --------------------------------------------------------------------------- #
@dataclass
class Schedule:
    """Users and timing of a Thread Group (all values in seconds)."""

    threads: str
    ramp_up: str
    duration: str
    delay: str = "0"
    delayed_start: bool = False


def thread_group(name, schedule, children, note=""):
    """Standard Thread Group with the scheduler on and infinite loops."""
    loop = ET.Element(
        "elementProp",
        name="ThreadGroup.main_controller",
        elementType="LoopController",
        guiclass="LoopControlPanel",
        testclass="LoopController",
        testname="Loop Controller",
        enabled="true",
    )
    loop.append(bool_prop("LoopController.continue_forever", False))
    loop.append(string_prop("LoopController.loops", "-1"))
    props = [comment(note)] if note else []
    props += [
        string_prop("ThreadGroup.on_sample_error", "continue"),
        loop,
        string_prop("ThreadGroup.num_threads", schedule.threads),
        string_prop("ThreadGroup.ramp_time", schedule.ramp_up),
        bool_prop("ThreadGroup.scheduler", True),
        string_prop("ThreadGroup.duration", schedule.duration),
        string_prop("ThreadGroup.delay", schedule.delay),
        bool_prop("ThreadGroup.same_user_on_next_iteration", True),
        bool_prop("ThreadGroup.delayedStart", schedule.delayed_start),
    ]
    return Node("ThreadGroup", "ThreadGroupGui", "ThreadGroup", name, props, children)


def save_config():
    """The saveConfig object every ResultCollector (listener) carries."""
    prop = ET.Element("objProp")
    ET.SubElement(prop, "name").text = "saveConfig"
    value = ET.SubElement(prop, "value", {"class": "SampleSaveConfiguration"})
    settings = [
        ("time", "true"),
        ("latency", "true"),
        ("timestamp", "true"),
        ("success", "true"),
        ("label", "true"),
        ("code", "true"),
        ("message", "true"),
        ("threadName", "true"),
        ("dataType", "false"),
        ("encoding", "false"),
        ("assertions", "true"),
        ("subresults", "true"),
        ("responseData", "false"),
        ("samplerData", "false"),
        ("xml", "false"),
        ("fieldNames", "true"),
        ("responseHeaders", "false"),
        ("requestHeaders", "false"),
        ("responseDataOnError", "false"),
        ("saveAssertionResultsFailureMessage", "true"),
        ("assertionsResultsToSave", "0"),
        ("bytes", "true"),
        ("sentBytes", "true"),
        ("url", "false"),
        ("threadCounts", "true"),
        ("idleTime", "false"),
        ("connectTime", "true"),
    ]
    for key, text in settings:
        ET.SubElement(value, key).text = text
    return prop


def listener(name, guiclass, errors_only=False, extra_props=None):
    """A ResultCollector-based listener (Aggregate Report, View Results Tree, ...)."""
    props = [
        bool_prop("ResultCollector.error_logging", errors_only),
        save_config(),
        string_prop("filename", ""),
    ]
    props += extra_props or []
    return Node("ResultCollector", guiclass, "ResultCollector", name, props)


def standard_listeners():
    """Listeners every plan has. In CLI mode the results go to the -l .jtl file."""
    return [
        listener("Aggregate Report", "StatVisualizer"),
        listener(
            "View Results Tree (errors only)",
            "ViewResultsFullVisualizer",
            errors_only=True,
        ),
    ]


def jsr223_listener(name, script, note):
    """JSR223 Listener running a cached Groovy script for every sample."""
    return Node(
        "JSR223Listener",
        "TestBeanGUI",
        "JSR223Listener",
        name,
        [
            comment(note),
            string_prop("scriptLanguage", "groovy"),
            string_prop("parameters", ""),
            string_prop("filename", ""),
            string_prop("cacheKey", "true"),
            string_prop("script", script),
        ],
    )


AUTO_STOP_SCRIPT = """\
// Stress test exit criterion: stop the test (gracefully) as soon as the error
// rate of the last 30 seconds is above max_error_pct (default 5%).
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.atomic.AtomicLong

double maxErrorPct = (props.getProperty('max_error_pct') ?: '5') as double
long minSamples = (props.getProperty('min_window_samples') ?: '100') as long
long windowSeconds = 30L

def result = sampleEvent.getResult()
String run = 'hw9.stress.' + (props.getProperty('TESTSTART.MS') ?: '0')
if (props.get(run + '.stopped') != null) {
    // A thread created by a ramp-up while the test was stopping is not told to
    // stop by JMeter: stop it after its first sample.
    result.setStopThread(true)
    return
}
def buckets = props.computeIfAbsent(run + '.buckets', { k -> new ConcurrentHashMap() })
long second = result.getEndTime().intdiv(1000)
AtomicLong[] counters = buckets.computeIfAbsent(second, { k -> [new AtomicLong(), new AtomicLong()] as AtomicLong[] })
counters[0].incrementAndGet()
if (!result.isSuccessful()) {
    counters[1].incrementAndGet()
}

long total = 0
long errors = 0
for (long s = second - windowSeconds + 1; s <= second; s++) {
    AtomicLong[] c = buckets.get(s)
    if (c != null) {
        total += c[0].get()
        errors += c[1].get()
    }
}
double errorPct = total == 0 ? 0.0d : errors * 100.0d / total
if (total >= minSamples && errorPct > maxErrorPct && props.putIfAbsent(run + '.stopped', 'true') == null) {
    log.warn(String.format('AUTO-STOP: %.1f%% errors in the last %d s (%d of %d samples) with %d active threads',
            errorPct, windowSeconds, errors, total, result.getAllThreads()))
    result.setStopTest(true)
    ctx.getEngine()?.stopTest(false)
}
"""

RECOVERY_MONITOR_SCRIPT = """\
// Spike test recovery monitor: every 5 seconds, log the p95 response time and
// the errors of the BASE users (the ones present before, during and after the
// spike) to jmeter.log, so recovery can be followed live in CLI mode.
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.ConcurrentLinkedQueue

def result = sampleEvent.getResult()
if (!result.getSampleLabel().endsWith('[base]')) {
    return
}
long start = (props.getProperty('TESTSTART.MS') ?: '0') as long
def windows = props.computeIfAbsent('hw9.spike.' + start, { k -> new ConcurrentHashMap() })
long window = (result.getEndTime() - start).intdiv(5000)
boolean opened = windows.putIfAbsent(window, new ConcurrentLinkedQueue()) == null
windows.get(window).add([result.getTime(), result.isSuccessful() ? 0L : 1L] as long[])

def previous = opened ? windows.get(window - 1) : null
if (previous != null && !previous.isEmpty()) {
    List<long[]> samples = new ArrayList<>(previous)
    List<Long> times = samples.collect { it[0] }.sort()
    long errors = samples.sum { it[1] } as long
    long p95 = times[(int) Math.ceil(times.size() * 0.95d) - 1]
    log.info(String.format('[recovery-monitor] %4d-%4d s  base samples=%4d  p95=%5d ms  errors=%d  active threads=%d',
            (window - 1) * 5, window * 5, times.size(), p95, errors, result.getAllThreads()))
}
"""


def test_plan(name, note, thread_groups, extra_listeners=None):
    """The Test Plan with shared config, the thread groups and the listeners."""
    udv = arguments(
        "TestPlan.user_defined_variables",
        [
            variable(
                "host",
                "${__P(host,jsonplaceholder.typicode.com)}",
                "Server under test (-Jhost=...)",
            ),
            variable(
                "protocol", "${__P(protocol,https)}", "http or https (-Jprotocol=...)"
            ),
            variable("port", "${__P(port,443)}", "443 for https (-Jport=...)"),
            variable(
                "max_response_ms",
                "${__P(max_response_ms,1500)}",
                "Hard limit for one request",
            ),
        ],
        guiclass="ArgumentsPanel",
        testclass="Arguments",
        testname="User Defined Variables",
        enabled="true",
    )
    duration_assertion = Node(
        "DurationAssertion",
        "DurationAssertionGui",
        "DurationAssertion",
        "Duration Assertion (every request < ${max_response_ms} ms)",
        [
            comment(
                "Hard limit per request. The p95 targets are checked on the results (see PERFORMANCE_STRATEGY.md)."
            ),
            string_prop("DurationAssertion.duration", "${max_response_ms}"),
        ],
    )
    children = [http_defaults(), header_manager(), csv_data_set(), duration_assertion]
    children += thread_groups
    children += standard_listeners() + (extra_listeners or [])
    return Node(
        "TestPlan",
        "TestPlanGui",
        "TestPlan",
        name,
        [
            comment(note),
            bool_prop("TestPlan.functional_mode", False),
            bool_prop("TestPlan.tearDown_on_shutdown", True),
            bool_prop("TestPlan.serialize_threadgroups", False),
            udv,
            string_prop("TestPlan.user_define_classpath", ""),
        ],
        children,
    )


# --------------------------------------------------------------------------- #
# The three plans                                                              #
# --------------------------------------------------------------------------- #
def load_plan():
    """Load test: 100 users, 30 s ramp-up, 5 minutes."""
    users = thread_group(
        "Load users",
        Schedule("${__P(threads,100)}", "${__P(rampup,30)}", "${__P(duration,300)}"),
        user_journey(scale=1.0),
        note="Normal load. Override with -Jthreads, -Jrampup and -Jduration (seconds).",
    )
    return test_plan(
        "HW9 Load Test - JSONPlaceholder",
        "Verifies normal operation: 100 concurrent users, 30 s ramp-up, 300 s in total, think time 1-4 s.",
        [users],
    )


def stress_plan():
    """Stress test: +50 users every 60 s up to 300, stops itself at > 5% errors."""
    total = (STRESS_STEPS - 1) * STRESS_STEP_SECONDS + STRESS_FINAL_HOLD_SECONDS
    steps = []
    for step in range(1, STRESS_STEPS + 1):
        delay = (step - 1) * STRESS_STEP_SECONDS
        steps.append(
            thread_group(
                f"Stress step {step}",
                Schedule(
                    "${__P(step_users,50)}", "10", str(total - delay), str(delay), True
                ),
                user_journey(scale=0.5),
                note=(
                    f"Adds 50 users (-Jstep_users) at t={delay} s, ramped over 10 s, who stay until the end "
                    f"(t={total} s). Together the {STRESS_STEPS} groups form a stepping load "
                    f"of 50, 100, ... {50 * STRESS_STEPS} users without plugins."
                ),
            )
        )
    auto_stop = jsr223_listener(
        "Exit criterion: auto-stop when error rate > 5% (30 s window)",
        AUTO_STOP_SCRIPT,
        "Change the threshold with -Jmax_error_pct=... The stop reason is written to the JMeter log.",
    )
    return test_plan(
        "HW9 Stress Test - JSONPlaceholder",
        (
            f"Finds the breaking point: 50 users, +50 every {STRESS_STEP_SECONDS} s up to {50 * STRESS_STEPS}, "
            f"last step held {STRESS_FINAL_HOLD_SECONDS} s ({total} s in total). Think time halved (0.5-2 s). "
            "Stops by itself when more than 5% of the requests of the last 30 s fail."
        ),
        steps,
        [auto_stop],
    )


def spike_plan():
    """Spike test: 25 base users; 200 more arrive together at t=60 s for 30 s."""
    base = thread_group(
        "Spike base",
        Schedule("${__P(base_users,25)}", "10", "240"),
        user_journey(scale=1.0, suffix=" [base]"),
        note="Continuous base load for the whole test (240 s). Its response times measure the recovery.",
    )
    barrier_timer = Node(
        "SyncTimer",
        "TestBeanGUI",
        "SyncTimer",
        "Synchronizing Timer (release all spike users at once)",
        [
            comment(
                "Group size 0 = every thread of the group. Timeout so a slow start cannot block the test."
            ),
            int_prop("groupSize", 0),
            long_prop("timeoutInMs", 10000),
        ],
    )
    barrier = Node(
        "TestAction",
        "TestActionGui",
        "TestAction",
        "Spike barrier (no sample)",
        [
            int_prop("ActionProcessor.action", 1),  # 1 = pause
            int_prop("ActionProcessor.target", 0),  # 0 = current thread
            string_prop("ActionProcessor.duration", "0"),
        ],
        [barrier_timer],
    )
    once = Node(
        "OnceOnlyController",
        "OnceOnlyControllerGui",
        "OnceOnlyController",
        "Once Only Controller",
        [],
        [barrier],
    )
    burst = thread_group(
        "Spike burst",
        Schedule("${__P(spike_users,200)}", "0", "30", delay="60", delayed_start=True),
        [once] + user_journey(scale=0.25, suffix=" [burst]"),
        note="Sudden burst: all threads are created at t=60 s, wait for each other, then hammer for 30 s.",
    )
    monitor = jsr223_listener(
        "Recovery monitor (p95 of base users every 5 s -> jmeter.log)",
        RECOVERY_MONITOR_SCRIPT,
        "Only reads results; the recovery time is computed from the .jtl by scripts/analyze_results.py.",
    )
    response_time_graph = listener(
        "Response Time Graph (5 s interval)",
        "RespTimeGraphVisualizer",
        extra_props=[string_prop("RespTimeGraph.interval", "5000")],
    )
    return test_plan(
        "HW9 Spike Test - JSONPlaceholder",
        (
            "Sudden traffic: 25 base users for 240 s; 200 extra users start together at t=60 s and leave at "
            "t=90 s, with a quarter of the normal think time. The 150 s after the spike measure recovery."
        ),
        [base, burst],
        [response_time_graph, monitor],
    )


# --------------------------------------------------------------------------- #
# Serialization                                                                #
# --------------------------------------------------------------------------- #
def hash_code(text):
    """Java String.hashCode(), the name JMeter gives the values of a Response Assertion."""
    value = 0
    for char in text:
        value = (31 * value + ord(char)) & 0xFFFFFFFF
    return value - (1 << 32) if value >= 1 << 31 else value


def append_nodes(parent_tree, nodes):
    """Write each node followed by the <hashTree> of its children."""
    for node in nodes:
        element = ET.SubElement(
            parent_tree,
            node.tag,
            guiclass=node.guiclass,
            testclass=node.testclass,
            testname=node.name,
            enabled="true",
        )
        for prop in node.props:
            element.append(prop)
        append_nodes(ET.SubElement(parent_tree, "hashTree"), node.children)


def write_plan(plan, path):
    """Serialize a Test Plan node to a .jmx file."""
    root = ET.Element(
        "jmeterTestPlan", version="1.2", properties="5.0", jmeter=JMETER_VERSION
    )
    append_nodes(ET.SubElement(root, "hashTree"), [plan])
    ET.indent(root, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as handle:
        handle.write(b'<?xml version="1.0" encoding="UTF-8"?>\n')
        handle.write(ET.tostring(root, encoding="utf-8"))
        handle.write(b"\n")
    print(f"Wrote {path.relative_to(HOMEWORK_DIR)}")


def main():
    """Build load_test.jmx, stress_test.jmx and spike_test.jmx."""
    write_plan(load_plan(), JMETER_DIR / "load_test.jmx")
    write_plan(stress_plan(), JMETER_DIR / "stress_test.jmx")
    write_plan(spike_plan(), JMETER_DIR / "spike_test.jmx")


if __name__ == "__main__":
    main()
