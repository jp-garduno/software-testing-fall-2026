import csv
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def prop(parent, name, value, kind="stringProp"):
    element = ET.SubElement(parent, kind, {"name": name})
    element.text = str(value)
    return element


def component(parent, tag, gui, name):
    return ET.SubElement(
        parent,
        tag,
        {"guiclass": gui, "testclass": tag, "testname": name, "enabled": "true"},
    )


def assertions(tree):
    assertion = component(tree, "ResponseAssertion", "AssertionGui", "HTTP 200")
    strings = ET.SubElement(
        assertion, "collectionProp", {"name": "Asserion.test_strings"}
    )
    prop(strings, "0", "200")
    prop(assertion, "Assertion.test_field", "Assertion.response_code")
    prop(assertion, "Assertion.assume_success", "false", "boolProp")
    prop(assertion, "Assertion.test_type", "8", "intProp")
    ET.SubElement(tree, "hashTree")
    duration = component(
        tree, "DurationAssertion", "DurationAssertionGui", "Respuesta menor de 500 ms"
    )
    prop(duration, "DurationAssertion.duration", "${__P(target_ms,500)}")
    ET.SubElement(tree, "hashTree")


def sampler(tree, method, path):
    name = f"{method} /tasks/id" if method == "PATCH" else f"{method} {path}"
    request = component(tree, "HTTPSamplerProxy", "HttpTestSampleGui", name)
    arguments = ET.SubElement(
        request,
        "elementProp",
        {"name": "HTTPsampler.Arguments", "elementType": "Arguments"},
    )
    collection = ET.SubElement(
        arguments, "collectionProp", {"name": "Arguments.arguments"}
    )
    if method == "PATCH":
        argument = ET.SubElement(
            collection, "elementProp", {"name": "", "elementType": "HTTPArgument"}
        )
        prop(argument, "HTTPArgument.always_encode", "false", "boolProp")
        prop(argument, "Argument.value", '{"done": ${done}}')
        prop(argument, "Argument.metadata", "")
    prop(request, "HTTPSampler.path", path)
    prop(request, "HTTPSampler.method", method)
    prop(request, "HTTPSampler.contentEncoding", "UTF-8")
    prop(request, "HTTPSampler.follow_redirects", "false", "boolProp")
    prop(request, "HTTPSampler.use_keepalive", "true", "boolProp")
    prop(request, "HTTPSampler.postBodyRaw", str(method == "PATCH").lower(), "boolProp")
    child = ET.SubElement(tree, "hashTree")
    assertions(child)


def workload(tree):
    for percentage, method, path in (
        (40, "GET", "/tasks"),
        (40, "PATCH", "/tasks/${task_id}"),
        (20, "GET", "/health"),
    ):
        controller = component(
            tree,
            "ThroughputController",
            "ThroughputControllerGui",
            f"{percentage}% {method}",
        )
        prop(controller, "ThroughputController.style", "1", "intProp")
        prop(controller, "ThroughputController.perThread", "true", "boolProp")
        prop(controller, "ThroughputController.maxThroughput", "1", "intProp")
        prop(controller, "ThroughputController.percentThroughput", percentage)
        sampler(ET.SubElement(tree, "hashTree"), method, path)


def thread_group(tree, name, users, ramp, duration, delay=0, sync=False):
    group = component(tree, "ThreadGroup", "ThreadGroupGui", name)
    prop(group, "ThreadGroup.on_sample_error", "continue")
    loop = ET.SubElement(
        group,
        "elementProp",
        {"name": "ThreadGroup.main_controller", "elementType": "LoopController"},
    )
    prop(loop, "LoopController.continue_forever", "false", "boolProp")
    prop(loop, "LoopController.loops", "-1", "intProp")
    for field, value in (
        ("num_threads", users),
        ("ramp_time", ramp),
        ("duration", duration),
        ("delay", delay),
    ):
        prop(group, "ThreadGroup." + field, value)
    prop(group, "ThreadGroup.scheduler", "true", "boolProp")
    prop(group, "ThreadGroup.same_user_on_next_iteration", "true", "boolProp")
    child = ET.SubElement(tree, "hashTree")
    dataset = component(child, "CSVDataSet", "TestBeanGUI", "Tareas de prueba")
    for field, value in (
        ("filename", "tasks.csv"),
        ("fileEncoding", "UTF-8"),
        ("variableNames", "task_id,done"),
        ("delimiter", ","),
        ("shareMode", "shareMode.thread"),
    ):
        prop(dataset, field, value)
    for field, value in (
        ("ignoreFirstLine", "true"),
        ("recycle", "true"),
        ("stopThread", "false"),
        ("quotedData", "true"),
    ):
        prop(dataset, field, value, "boolProp")
    ET.SubElement(child, "hashTree")
    timer = component(
        child,
        "UniformRandomTimer",
        "UniformRandomTimerGui",
        "Pausa de usuario: 300-700 ms",
    )
    prop(timer, "ConstantTimer.delay", "${__P(think_min,300)}")
    prop(timer, "RandomTimer.range", "${__P(think_range,400)}")
    ET.SubElement(child, "hashTree")
    if sync:
        once = component(
            child,
            "OnceOnlyController",
            "OnceOnlyControllerGui",
            "Inicio simultáneo del pico",
        )
        once_tree = ET.SubElement(child, "hashTree")
        barrier = component(
            once_tree, "SyncTimer", "TestBeanGUI", "Barrera de usuarios"
        )
        prop(barrier, "groupSize", "0", "intProp")
        prop(barrier, "timeoutInMs", "5000", "longProp")
        ET.SubElement(once_tree, "hashTree")
        sampler(once_tree, "GET", "/tasks")
    workload(child)


def create_plan(scenario):
    root = ET.Element(
        "jmeterTestPlan", {"version": "1.2", "properties": "5.0", "jmeter": "5.6.3"}
    )
    top = ET.SubElement(root, "hashTree")
    plan = component(top, "TestPlan", "TestPlanGui", f"To-Do API: {scenario}")
    prop(plan, "TestPlan.serialize_threadgroups", "false", "boolProp")
    args = ET.SubElement(
        plan,
        "elementProp",
        {"name": "TestPlan.user_defined_variables", "elementType": "Arguments"},
    )
    ET.SubElement(args, "collectionProp", {"name": "Arguments.arguments"})
    tree = ET.SubElement(top, "hashTree")
    defaults = component(tree, "ConfigTestElement", "HttpDefaultsGui", "API local")
    for field, value in (
        ("domain", "127.0.0.1"),
        ("port", "${__P(port,8091)}"),
        ("protocol", "http"),
        ("implementation", "HttpClient4"),
        ("connect_timeout", "2000"),
        ("response_timeout", "5000"),
    ):
        prop(defaults, "HTTPSampler." + field, value)
    ET.SubElement(tree, "hashTree")
    headers = component(tree, "HeaderManager", "HeaderPanel", "JSON")
    collection = ET.SubElement(
        headers, "collectionProp", {"name": "HeaderManager.headers"}
    )
    header = ET.SubElement(
        collection, "elementProp", {"name": "", "elementType": "Header"}
    )
    prop(header, "Header.name", "Content-Type")
    prop(header, "Header.value", "application/json")
    ET.SubElement(tree, "hashTree")
    if scenario == "load":
        thread_group(
            tree, "load", "${__P(users,8)}", "${__P(ramp,10)}", "${__P(duration,90)}"
        )
    elif scenario == "stress":
        for index, increment in enumerate((8, 8, 16, 32, 64)):
            thread_group(
                tree, f"stress_{index + 1}", increment, 1, 110 - index * 20, index * 20
            )
        listener = component(
            tree,
            "JSR223Listener",
            "TestBeanGUI",
            "Detener al superar 5% en 200 muestras",
        )
        prop(listener, "scriptLanguage", "groovy")
        prop(listener, "cacheKey", "true")
        prop(
            listener,
            "script",
            """def result = sampleEvent.getResult()
synchronized (props) {
    def window = props.get('stress_window')
    if (window == null) { window = new LinkedList(); props.put('stress_window', window) }
    window.add(result.isSuccessful() ? 0 : 1)
    if (window.size() > 200) window.removeFirst()
    if (window.size() == 200 && window.sum() > 10 && props.get('stress_stopped') == null) {
        props.put('stress_stopped', 'true')
        def info = [timestamp: System.currentTimeMillis(), users: result.getAllThreads(), error_pct: window.sum() / 2.0]
        new File(props.getProperty('stop_file', 'stress_stop.json')).text = groovy.json.JsonOutput.toJson(info)
        ctx.getEngine().askThreadsToStop()
    }
}""",
        )
        ET.SubElement(tree, "hashTree")
    else:
        thread_group(tree, "base", 8, 5, 120)
        thread_group(tree, "spike", 128, 0, 20, 30, sync=True)
    for gui, name in (
        ("StatVisualizer", "Aggregate Report"),
        ("ViewResultsFullVisualizer", "View Results Tree"),
    ):
        listener = component(tree, "ResultCollector", gui, name)
        listener.set("enabled", "false")
        prop(listener, "filename", "")
        prop(listener, "ResultCollector.error_logging", "false", "boolProp")
        ET.SubElement(tree, "hashTree")
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(
        ROOT / f"jmeter/{scenario}_test.jmx", encoding="UTF-8", xml_declaration=True
    )


def main():
    for scenario in ("load", "stress", "spike"):
        create_plan(scenario)
    with (ROOT / "jmeter/tasks.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("task_id", "done"))
        writer.writerows(
            (number, "true" if number % 2 else "false") for number in range(1, 129)
        )


if __name__ == "__main__":
    main()
