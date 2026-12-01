"""Write the three Homework 9 JMeter plans. Run once, then this file can be deleted."""

from pathlib import Path

OUT = Path(__file__).resolve().parent

SAVE_CONFIG = """
        <objProp>
          <name>saveConfig</name>
          <value class="SampleSaveConfiguration">
            <time>true</time>
            <latency>true</latency>
            <timestamp>true</timestamp>
            <success>true</success>
            <label>true</label>
            <code>true</code>
            <message>true</message>
            <threadName>true</threadName>
            <dataType>true</dataType>
            <encoding>false</encoding>
            <assertions>true</assertions>
            <subresults>false</subresults>
            <responseData>false</responseData>
            <samplerData>false</samplerData>
            <xml>false</xml>
            <fieldNames>true</fieldNames>
            <responseHeaders>false</responseHeaders>
            <requestHeaders>false</requestHeaders>
            <responseDataOnError>false</responseDataOnError>
            <saveAssertionResultsFailureMessage>true</saveAssertionResultsFailureMessage>
            <assertionsResultsToSave>0</assertionsResultsToSave>
            <bytes>true</bytes>
            <sentBytes>true</sentBytes>
            <url>true</url>
            <threadCounts>true</threadCounts>
            <idleTime>true</idleTime>
            <connectTime>true</connectTime>
          </value>
        </objProp>
        <stringProp name="filename"></stringProp>"""


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def timer(name: str, offset_ms: int, range_ms: int) -> str:
    return f"""
        <UniformRandomTimer guiclass="UniformRandomTimerGui" testclass="UniformRandomTimer" testname="{esc(name)}" enabled="true">
          <stringProp name="ConstantTimer.delay">{offset_ms}</stringProp>
          <stringProp name="RandomTimer.range">{range_ms}</stringProp>
        </UniformRandomTimer>
        <hashTree/>"""


def status_assertion(code: str) -> str:
    return f"""
        <ResponseAssertion guiclass="AssertionGui" testclass="ResponseAssertion" testname="Status {code}" enabled="true">
          <collectionProp name="Asserion.test_strings">
            <stringProp name="0">{code}</stringProp>
          </collectionProp>
          <stringProp name="Assertion.custom_message">Expected HTTP {code}</stringProp>
          <stringProp name="Assertion.test_field">Assertion.response_code</stringProp>
          <boolProp name="Assertion.assume_success">false</boolProp>
          <intProp name="Assertion.test_type">8</intProp>
        </ResponseAssertion>
        <hashTree/>"""


def duration_assertion(ms: int, warmup_ms: int = 0) -> str:
    if warmup_ms:
        script = f"""
props.putIfAbsent('spike.test.start.ms', Long.toString(prev.getStartTime()))
def testStart = Long.parseLong(props.get('spike.test.start.ms').toString())
if (prev.getStartTime() - testStart >= {warmup_ms}L && prev.getTime() > {ms}L) {{
    AssertionResult.setFailure(true)
    AssertionResult.setFailureMessage("The operation lasted too long: it took ${{prev.getTime()}} ms, above the {ms} ms limit.")
}}"""
        return f"""
        <JSR223Assertion guiclass="TestBeanGUI" testclass="JSR223Assertion" testname="Duration under {ms} ms after warm-up" enabled="true">
          <stringProp name="cacheKey">true</stringProp>
          <stringProp name="filename"></stringProp>
          <stringProp name="parameters"></stringProp>
          <stringProp name="script">{esc(script)}</stringProp>
          <stringProp name="scriptLanguage">groovy</stringProp>
        </JSR223Assertion>
        <hashTree/>"""
    return f"""
        <DurationAssertion guiclass="DurationAssertionGui" testclass="DurationAssertion" testname="Duration under {ms} ms" enabled="true">
          <stringProp name="DurationAssertion.duration">{ms}</stringProp>
        </DurationAssertion>
        <hashTree/>"""


def header_json() -> str:
    return """
        <HeaderManager guiclass="HeaderPanel" testclass="HeaderManager" testname="Content-Type JSON" enabled="true">
          <collectionProp name="HeaderManager.headers">
            <elementProp name="" elementType="Header">
              <stringProp name="Header.name">Content-Type</stringProp>
              <stringProp name="Header.value">application/json</stringProp>
            </elementProp>
          </collectionProp>
        </HeaderManager>
        <hashTree/>"""


def http(name: str, method: str, path: str, children: str, body: str | None = None) -> str:
    if body is None:
        arguments = """
          <elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" testclass="Arguments" testname="User Defined Variables">
            <collectionProp name="Arguments.arguments"/>
          </elementProp>
          <boolProp name="HTTPSampler.postBodyRaw">false</boolProp>"""
    else:
        arguments = f"""
          <boolProp name="HTTPSampler.postBodyRaw">true</boolProp>
          <elementProp name="HTTPsampler.Arguments" elementType="Arguments">
            <collectionProp name="Arguments.arguments">
              <elementProp name="" elementType="HTTPArgument">
                <boolProp name="HTTPArgument.always_encode">false</boolProp>
                <stringProp name="Argument.value">{esc(body)}</stringProp>
                <stringProp name="Argument.metadata">=</stringProp>
              </elementProp>
            </collectionProp>
          </elementProp>"""
    return f"""
        <HTTPSamplerProxy guiclass="HttpTestSampleGui" testclass="HTTPSamplerProxy" testname="{esc(name)}" enabled="true">{arguments}
          <stringProp name="HTTPSampler.path">{path}</stringProp>
          <stringProp name="HTTPSampler.method">{method}</stringProp>
          <boolProp name="HTTPSampler.follow_redirects">true</boolProp>
          <boolProp name="HTTPSampler.auto_redirects">false</boolProp>
          <boolProp name="HTTPSampler.use_keepalive">true</boolProp>
          <boolProp name="HTTPSampler.DO_MULTIPART_POST">false</boolProp>
          <stringProp name="HTTPSampler.embedded_url_re"></stringProp>
          <stringProp name="HTTPSampler.connect_timeout"></stringProp>
          <stringProp name="HTTPSampler.response_timeout"></stringProp>
        </HTTPSamplerProxy>
        <hashTree>{children}
        </hashTree>"""


POST_BODY = '{"title":"perf-test","body":"homework-9 load","userId":1}'
PUT_BODY = '{"id":1,"title":"perf-test-updated","body":"homework-9 load","userId":1}'


def browse_marker() -> str:
    return """
        <JSR223PostProcessor guiclass="TestBeanGUI" testclass="JSR223PostProcessor" testname="Mark Browse workflow selected" enabled="true">
          <stringProp name="cacheKey">true</stringProp>
          <stringProp name="filename"></stringProp>
          <stringProp name="parameters"></stringProp>
          <stringProp name="script">vars.put('browseChosen', 'true')</stringProp>
          <stringProp name="scriptLanguage">groovy</stringProp>
        </JSR223PostProcessor>
        <hashTree/>"""


def browse_fragment(mark_workflow: bool = False, duration_warmup_ms: int = 0) -> str:
    list_children = (
        timer("Think time 2-5 s", 2000, 3000)
        + status_assertion("200")
        + duration_assertion(800, duration_warmup_ms)
    )
    if mark_workflow:
        list_children += browse_marker()
    get_list = http(
        "GET /posts",
        "GET",
        "/posts",
        list_children,
    )
    get_one = http(
        "GET /posts/{id}",
        "GET",
        "/posts/${id}",
        timer("Think time 3-8 s", 3000, 5000)
        + status_assertion("200")
        + duration_assertion(500, duration_warmup_ms),
    )
    get_comments = http(
        "GET /posts/{id}/comments",
        "GET",
        "/posts/${id}/comments",
        timer("Think time 1-3 s", 1000, 2000)
        + status_assertion("200")
        + duration_assertion(600, duration_warmup_ms),
    )
    return f"""
        <TestFragmentController guiclass="TestFragmentControllerGui" testclass="TestFragmentController" testname="Fragment Browse and Read" enabled="true"/>
        <hashTree>
          <CSVDataSet guiclass="TestBeanGUI" testclass="CSVDataSet" testname="Post ids" enabled="true">
            <stringProp name="delimiter">,</stringProp>
            <stringProp name="fileEncoding">UTF-8</stringProp>
            <stringProp name="filename">post_ids.csv</stringProp>
            <boolProp name="ignoreFirstLine">true</boolProp>
            <boolProp name="quotedData">false</boolProp>
            <boolProp name="recycle">true</boolProp>
            <stringProp name="shareMode">shareMode.all</stringProp>
            <boolProp name="stopThread">false</boolProp>
            <stringProp name="variableNames">id</stringProp>
          </CSVDataSet>
          <hashTree/>{get_list}{get_one}{get_comments}
        </hashTree>"""


def write_fragment(duration_warmup_ms: int = 0) -> str:
    get_one = http(
        "GET /posts/1",
        "GET",
        "/posts/1",
        timer("Think time 1-3 s", 1000, 2000)
        + status_assertion("200")
        + duration_assertion(500, duration_warmup_ms),
    )
    post = http(
        "POST /posts",
        "POST",
        "/posts",
        timer("Think time 2-4 s", 2000, 2000)
        + header_json()
        + status_assertion("201")
        + duration_assertion(800, duration_warmup_ms),
        POST_BODY,
    )
    put = http(
        "PUT /posts/1",
        "PUT",
        "/posts/1",
        timer("Think time 1-2 s", 1000, 1000)
        + header_json()
        + status_assertion("200")
        + duration_assertion(800, duration_warmup_ms),
        PUT_BODY,
    )
    return f"""
        <TestFragmentController guiclass="TestFragmentControllerGui" testclass="TestFragmentController" testname="Fragment Create and Update" enabled="true"/>
        <hashTree>{get_one}{post}{put}
        </hashTree>"""


def module(plan_name: str, fragment_name: str, title: str) -> str:
    return f"""
          <ModuleController guiclass="ModuleControllerGui" testclass="ModuleController" testname="{esc(title)}" enabled="true">
            <collectionProp name="ModuleController.node_path">
              <stringProp name="0">WorkBench</stringProp>
              <stringProp name="1">{esc(plan_name)}</stringProp>
              <stringProp name="2">{esc(fragment_name)}</stringProp>
            </collectionProp>
          </ModuleController>
          <hashTree/>"""


def reset_workflow_selection() -> str:
    return """
          <JSR223Sampler guiclass="TestBeanGUI" testclass="JSR223Sampler" testname="Reset workflow selection" enabled="true">
            <stringProp name="cacheKey">true</stringProp>
            <stringProp name="filename"></stringProp>
            <stringProp name="parameters"></stringProp>
            <stringProp name="script">vars.put('browseChosen', 'false')
SampleResult.setIgnore()</stringProp>
            <stringProp name="scriptLanguage">groovy</stringProp>
          </JSR223Sampler>
          <hashTree/>"""


def if_controller(condition: str, title: str, children: str) -> str:
    return f"""
          <IfController guiclass="IfControllerPanel" testclass="IfController" testname="{esc(title)}" enabled="true">
            <stringProp name="IfController.condition">{esc(condition)}</stringProp>
            <boolProp name="IfController.evaluateAll">false</boolProp>
          </IfController>
          <hashTree>{children}
          </hashTree>"""


def thread_group(
    name: str,
    threads: int,
    ramp: int,
    duration: int,
    delay: int,
    children: str,
) -> str:
    return f"""
        <ThreadGroup guiclass="ThreadGroupGui" testclass="ThreadGroup" testname="{esc(name)}" enabled="true">
          <stringProp name="ThreadGroup.on_sample_error">continue</stringProp>
          <elementProp name="ThreadGroup.main_controller" elementType="LoopController" guiclass="LoopControlPanel" testclass="LoopController" testname="Loop Controller">
            <boolProp name="LoopController.continue_forever">true</boolProp>
            <stringProp name="LoopController.loops">-1</stringProp>
          </elementProp>
          <stringProp name="ThreadGroup.num_threads">{threads}</stringProp>
          <stringProp name="ThreadGroup.ramp_time">{ramp}</stringProp>
          <boolProp name="ThreadGroup.scheduler">true</boolProp>
          <stringProp name="ThreadGroup.duration">{duration}</stringProp>
          <stringProp name="ThreadGroup.delay">{delay}</stringProp>
          <boolProp name="ThreadGroup.same_user_on_next_iteration">true</boolProp>
        </ThreadGroup>
        <hashTree>{children}
        </hashTree>"""


def throughput(percent: float, per_thread: bool, title: str, children: str) -> str:
    per = "true" if per_thread else "false"
    return f"""
          <ThroughputController guiclass="ThroughputControllerGui" testclass="ThroughputController" testname="{esc(title)}" enabled="true">
            <intProp name="ThroughputController.style">1</intProp>
            <boolProp name="ThroughputController.perThread">{per}</boolProp>
            <intProp name="ThroughputController.maxThroughput">1</intProp>
            <FloatProperty>
              <name>ThroughputController.percentThroughput</name>
              <value>{percent:.1f}</value>
              <savedValue>0.0</savedValue>
            </FloatProperty>
          </ThroughputController>
          <hashTree>{children}
          </hashTree>"""


def spike_barrier() -> str:
    return """
          <OnceOnlyController guiclass="OnceOnlyControllerGui" testclass="OnceOnlyController" testname="Synchronized spike start" enabled="true"/>
          <hashTree>
            <JSR223Sampler guiclass="TestBeanGUI" testclass="JSR223Sampler" testname="Spike barrier" enabled="true">
              <stringProp name="cacheKey">true</stringProp>
              <stringProp name="filename"></stringProp>
              <stringProp name="parameters"></stringProp>
              <stringProp name="script">SampleResult.setIgnore()</stringProp>
              <stringProp name="scriptLanguage">groovy</stringProp>
            </JSR223Sampler>
            <hashTree>
              <SyncTimer guiclass="TestBeanGUI" testclass="SyncTimer" testname="Release spike threads together" enabled="true">
                <intProp name="groupSize">0</intProp>
                <longProp name="timeoutInMs">5000</longProp>
              </SyncTimer>
              <hashTree/>
            </hashTree>
          </hashTree>"""


def listeners() -> str:
    return f"""
        <ResultCollector guiclass="StatVisualizer" testclass="ResultCollector" testname="Aggregate Report" enabled="true">
          <boolProp name="ResultCollector.error_logging">false</boolProp>{SAVE_CONFIG}
        </ResultCollector>
        <hashTree/>
        <ResultCollector guiclass="ViewResultsFullVisualizer" testclass="ResultCollector" testname="View Results Tree" enabled="false">
          <boolProp name="ResultCollector.error_logging">false</boolProp>{SAVE_CONFIG}
        </ResultCollector>
        <hashTree/>"""


def defaults() -> str:
    return """
        <ConfigTestElement guiclass="HttpDefaultsGui" testclass="ConfigTestElement" testname="HTTP Request Defaults" enabled="true">
          <elementProp name="HTTPsampler.Arguments" elementType="Arguments" guiclass="HTTPArgumentsPanel" testclass="Arguments" testname="User Defined Variables">
            <collectionProp name="Arguments.arguments"/>
          </elementProp>
          <stringProp name="HTTPSampler.domain">jsonplaceholder.typicode.com</stringProp>
          <stringProp name="HTTPSampler.port"></stringProp>
          <stringProp name="HTTPSampler.protocol">https</stringProp>
          <stringProp name="HTTPSampler.contentEncoding">UTF-8</stringProp>
          <stringProp name="HTTPSampler.path"></stringProp>
          <stringProp name="HTTPSampler.concurrentPool">6</stringProp>
          <stringProp name="HTTPSampler.connect_timeout">5000</stringProp>
          <stringProp name="HTTPSampler.response_timeout">10000</stringProp>
        </ConfigTestElement>
        <hashTree/>"""


def plan(
    name: str,
    comments: str,
    body: str,
    mark_browse_workflow: bool = False,
    duration_warmup_ms: int = 0,
) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<jmeterTestPlan version="1.2" properties="5.0" jmeter="5.6.3">
  <hashTree>
    <TestPlan guiclass="TestPlanGui" testclass="TestPlan" testname="{esc(name)}" enabled="true">
      <stringProp name="TestPlan.comments">{esc(comments)}</stringProp>
      <boolProp name="TestPlan.functional_mode">false</boolProp>
      <boolProp name="TestPlan.tearDown_on_shutdown">true</boolProp>
      <boolProp name="TestPlan.serialize_threadgroups">false</boolProp>
      <elementProp name="TestPlan.user_defined_variables" elementType="Arguments" guiclass="ArgumentsPanel" testclass="Arguments" testname="User Defined Variables">
        <collectionProp name="Arguments.arguments"/>
      </elementProp>
      <stringProp name="TestPlan.user_define_classpath"></stringProp>
    </TestPlan>
    <hashTree>{defaults()}{browse_fragment(mark_browse_workflow, duration_warmup_ms)}{write_fragment(duration_warmup_ms)}{body}{listeners()}
    </hashTree>
  </hashTree>
</jmeterTestPlan>
"""


LOAD_COMMENTS = """Option A, JSONPlaceholder. Load test from PERFORMANCE_STRATEGY.md.
4 users: 3 Browse and Read, 1 Create and Update.
Ramp-up 8 seconds. Scheduler duration 188 seconds (8 seconds ramp plus 180 seconds steady).
Think time is a Uniform Random Timer on each sampler.
post_ids.csv supplies ${id} from 1 to 100. The same id is reused for the detail and comments calls in that iteration.
Connect timeout 5000 ms. Response timeout 10000 ms.
Duration assertions use the p95 budgets: list 800 ms, detail 500 ms, comments 600 ms, POST 800 ms, PUT 800 ms.
POST expects HTTP 201. Every other sampler expects HTTP 200.
Run from this directory:
jmeter -n -t load_test.jmx -l ..\\results\\load_test_results.jtl -e -o ..\\results\\load_test_report
JMeter 5.6.3: C:\\Program Files\\apache-jmeter-5.6.3\\bin
"""

STRESS_COMMENTS = """Option A, JSONPlaceholder. Stress test from PERFORMANCE_STRATEGY.md.
The Stepping Thread Group plugin is not installed in this JMeter, so four standard thread groups reach 2, 4, 8, and 16 users at t=0s, 45s, 90s, and 135s.
Each group ramps up over 15 seconds; the following 30 seconds are observed before the next step. All groups stop at t=180s. Ceiling is 16 users.
The per-thread 70 percent Throughput Controller chooses Browse and Read. If it does not select Browse for that iteration, a complementary If Controller runs Create and Update, so each iteration runs exactly one workflow.
The JTL records timestamp, success, response code, elapsed time, and thread name, which identifies the step. Stop if a step's error rate exceeds 5 percent or combined p95 exceeds 3000 ms. The plan has a hard stop at 180 seconds and never exceeds 16 users.
Same HTTP samplers, timers, assertions, timeouts, and post_ids.csv as the load test.
Run from this directory:
jmeter -n -t stress_test.jmx -l ..\\results\\stress_test_results.jtl -j ..\\results\\stress_test.log -e -o ..\\results\\stress_test_report -Jjmeter.save.saveservice.autoflush=true
"""

SPIKE_COMMENTS = """Option A, JSONPlaceholder. Spike test from PERFORMANCE_STRATEGY.md.
Base: 1 Browse and Read thread and 1 Create and Update thread, ramp-up 4 seconds, duration 180 seconds.
Spike: 4 Browse and Read threads and 2 Create and Update threads, startup delay 60 seconds, ramp-up 1 second, duration 20 seconds.
Duration assertions are not scored during the first 20 seconds; raw warm-up samples remain in the JTL. HTTP status assertions remain active throughout.
Each spike group has a Once Only synchronizing timer so the threads in that group release their first request together. The barrier sample is ignored and is not written to the results.
Same samplers, timers, assertions, timeouts, and post_ids.csv as the load test.
Run from this directory:
jmeter -n -t spike_test.jmx -l ..\\results\\spike_test_results.jtl -j ..\\results\\spike_test.log -e -o ..\\results\\spike_test_report -Jjmeter.save.saveservice.autoflush=true
"""


def load_body(plan_name: str) -> str:
    browse = module(plan_name, "Fragment Browse and Read", "Run Browse and Read")
    write = module(plan_name, "Fragment Create and Update", "Run Create and Update")
    return thread_group("Browse and Read (3 users)", 3, 8, 188, 0, browse) + thread_group(
        "Create and Update (1 user)", 1, 8, 188, 0, write
    )


def stress_body(plan_name: str) -> str:
    browse = module(plan_name, "Fragment Browse and Read", "Run Browse and Read")
    write = module(plan_name, "Fragment Create and Update", "Run Create and Update")
    children = reset_workflow_selection() + throughput(
        70.0, True, "70% Browse and Read", browse
    ) + if_controller(
        "${__groovy(vars.get('browseChosen') != 'true')}",
        "Complementary 30% Create and Update",
        write,
    )
    steps = [
        ("Step 1: 2 users from 0s", 2, 15, 180, 0),
        ("Step 2: +2 users at 45s (4 total)", 2, 15, 135, 45),
        ("Step 3: +4 users at 90s (8 total)", 4, 15, 90, 90),
        ("Step 4: +8 users at 135s (16 total)", 8, 15, 45, 135),
    ]
    return "".join(thread_group(name, threads, ramp, duration, delay, children) for name, threads, ramp, duration, delay in steps)


def spike_body(plan_name: str) -> str:
    browse = module(plan_name, "Fragment Browse and Read", "Run Browse and Read")
    write = module(plan_name, "Fragment Create and Update", "Run Create and Update")
    return (
        thread_group("Base Browse and Read (1 user)", 1, 4, 180, 0, browse)
        + thread_group("Base Create and Update (1 user)", 1, 4, 180, 0, write)
        + thread_group("Spike Browse and Read (4 users)", 4, 1, 20, 60, spike_barrier() + browse)
        + thread_group("Spike Create and Update (2 users)", 2, 1, 20, 60, spike_barrier() + write)
    )


def main() -> None:
    plans = {
        "load_test.jmx": ("JSONPlaceholder load test", LOAD_COMMENTS, load_body, False, 0),
        "stress_test.jmx": ("JSONPlaceholder stress test", STRESS_COMMENTS, stress_body, True, 0),
        "spike_test.jmx": ("JSONPlaceholder spike test", SPIKE_COMMENTS, spike_body, False, 20_000),
    }
    for filename, (name, comments, body_fn, mark_browse_workflow, duration_warmup_ms) in plans.items():
        xml = plan(name, comments, body_fn(name), mark_browse_workflow, duration_warmup_ms)
        (OUT / filename).write_text(xml, encoding="utf-8")
        print(f"wrote {filename} ({len(xml)} chars)")
    ids = "id\n" + "\n".join(str(i) for i in range(1, 101)) + "\n"
    (OUT / "post_ids.csv").write_text(ids, encoding="utf-8")
    print("wrote post_ids.csv")


if __name__ == "__main__":
    main()
