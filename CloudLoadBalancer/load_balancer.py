from flask import Flask, request, jsonify, send_from_directory
import os
import time
import threading
import hmac
import requests

from traffic_collector import TrafficCollector
from traffic_profiling_agent import TrafficProfilingAgent
from resource_monitoring_agent import ResourceMonitoringAgent
from decision_routing_agent import DecisionRoutingAgent
from sla_reflection_agent import SLAReflectionAgent
from failure_monitor import FailureMonitor
from agent_memory import AgentMemory
from dashboard import get_dashboard_html

# ============================================================
# PERFORMANCE SETTINGS
# ============================================================

# One shared HTTP session reuses connections to the backends
# instead of opening a new TCP connection for every request.
http = requests.Session()
http.mount(
    "http://",
    requests.adapters.HTTPAdapter(pool_connections=50, pool_maxsize=100)
)

# Set to True only when debugging. Printing on every request is slow.
VERBOSE = False


def log(message):
    if VERBOSE:
        print(message)


app = Flask(__name__)


# ============================================================
# BACKEND SERVERS
# ============================================================

servers = [
    ("Server 1", "http://server1-service:5000"),
    ("Server 2", "http://server2-service:5000"),
    ("Server 3", "http://server3-service:5000")
]


# ============================================================
# LOAD BALANCER STATE
# ============================================================

request_count = 0
state_lock = threading.RLock()

server_counts = {
    "Server 1": 0,
    "Server 2": 0,
    "Server 3": 0
}

# Track concurrent requests per backend. A request finishing must not
# reset the count while other requests to the same server are still active.
active_server_requests = {
    "Server 1": 0,
    "Server 2": 0,
    "Server 3": 0
}
last_latency_by_server = {
    "Server 1": 0.0,
    "Server 2": 0.0,
    "Server 3": 0.0
}


def update_server_activity(server_name, delta=0, latency_ms=None):
    """Update concurrent request counts safely and publish the current count."""
    with state_lock:
        active_server_requests[server_name] = max(
            0, active_server_requests.get(server_name, 0) + delta
        )
        if latency_ms is not None:
            last_latency_by_server[server_name] = float(latency_ms)
        active_now = active_server_requests[server_name]
        latest_latency = last_latency_by_server[server_name]

    resource_monitor.update_application_metrics(
        server_name=server_name,
        active_connections=active_now,
        latency_ms=latest_latency
    )
    return active_now


# ============================================================
# AGENTS
# ============================================================

traffic_collector = TrafficCollector()
traffic_profiler = TrafficProfilingAgent()
resource_monitor = ResourceMonitoringAgent()
decision_agent = DecisionRoutingAgent()

# SLA Reflection Agent
sla_agent = SLAReflectionAgent()

# Failure Monitoring Agent
# 3 failures in a row -> server blocked for 10 seconds.
failure_monitor = FailureMonitor(
    failure_threshold=3,
    cooldown_seconds=10.0
)

# Each request may be tried on at most this many different servers.
MAX_ATTEMPTS = 2

# Backend call timeouts in seconds: (connect, read)
BACKEND_TIMEOUT = (1.0, 2.0)

# ------------------------------------------------------------
# ROUTING MODE (used by the comparison experiment)
#   "agentic"     : full system - Decision Agent, Failure Monitor, retry
#   "round_robin" : traditional baseline - plain rotation, no health
#                   checks, no retry (everything else stays the same)
# Can be changed at run time with POST /admin/mode
# ------------------------------------------------------------
VALID_ROUTING_MODES = ("agentic", "round_robin")
ROUTING_MODE = os.environ.get("ROUTING_MODE", "agentic")
if ROUTING_MODE not in VALID_ROUTING_MODES:
    ROUTING_MODE = "agentic"

_round_robin_lock = threading.Lock()
_round_robin_counter = 0

# Agent Memory
memory = AgentMemory()

# Connect Agent Memory to Decision/Routing Agent
decision_agent.set_memory(memory)


# ============================================================
# LATEST INFORMATION FOR THE DASHBOARD
# ============================================================

latest_profile = {
    "workload_type": "-",
    "traffic_state": "-",
    "rate_variance": 0.0
}

latest_decision = {
    "selected_server": None,
    "selected_score": 0.0,
    "server_scores": [],
    "decision": "-"
}


# ============================================================
# LATEST SLA INFORMATION
# ============================================================

latest_sla = {
    "actual_latency_ms": 0.0,
    "sla_limit_ms": 500,
    "status": "-"
}


# ============================================================
# METRICS ENDPOINT
# The dashboard request itself is not application traffic.
# ============================================================

@app.route("/metrics", methods=["GET"])
def metrics():

    # Traffic Collector metrics
    metrics_data = traffic_collector.get_current_metrics()

    # Request counts
    with state_lock:
        metrics_data["server_counts"] = dict(server_counts)
        metrics_data["active_server_requests"] = dict(active_server_requests)

    # Traffic Profiling Agent information
    metrics_data["workload_type"] = latest_profile["workload_type"]
    metrics_data["traffic_state"] = latest_profile["traffic_state"]
    metrics_data["rate_variance"] = latest_profile["rate_variance"]

    # Latest Decision / Routing Agent result
    metrics_data["latest_decision"] = latest_decision

    # Latest SLA Reflection result
    metrics_data["latest_sla"] = latest_sla

    # SLA overall statistics
    metrics_data["sla_statistics"] = (
        sla_agent.get_statistics()
    )

    metrics_data["routing_mode"] = ROUTING_MODE

    # Failure Monitoring Agent status
    metrics_data["failure_monitor"] = (
        failure_monitor.get_status()
    )

    # SLA per-server statistics
    metrics_data["server_sla_statistics"] = (
        sla_agent.get_server_statistics()
    )

    # Agent Memory statistics
    metrics_data["memory_size"] = (
        memory.get_memory_size()
    )

    metrics_data["memory_server_statistics"] = (
        memory.get_all_server_statistics()
    )

    # Resource Monitoring Agent information
    try:

        metrics_data["resource_metrics"] = (
            resource_monitor.get_all_metrics()
        )

    except Exception as error:

        print(f"Resource monitoring error: {error}")

        metrics_data["resource_metrics"] = {}

    # The Servers tab must agree with the Failures tab. Kubernetes may say a
    # pod is ready while the Failure Monitor cannot reach the server (for
    # example a broken Service). In that case show the Failure Monitor state.
    # This changes only what /metrics reports, not how requests are routed.
    try:

        failure_servers = metrics_data["failure_monitor"]["servers"]

        combined = {}

        for server_name, server_info in metrics_data["resource_metrics"].items():

            state = failure_servers.get(server_name, {}).get("status")

            if state in ("UNHEALTHY", "RECOVERING"):

                server_info = dict(server_info)

                server_info["health"] = 0

                server_info["health_status"] = state

            combined[server_name] = server_info

        metrics_data["resource_metrics"] = combined

    except Exception as error:

        print(f"Health overlay error: {error}")

    # Most recent application request
    recent_records = traffic_collector.get_recent_records(1)

    if recent_records:

        latest = recent_records[-1]

        metrics_data["last_request"] = {
            "request_id": latest["request_id"],
            "method": latest["method"],
            "endpoint": latest["endpoint"],
            "payload_size": latest["payload_size"],
            "request_rate": latest["request_rate"],
            "active_requests": latest["active_requests"]
        }

    else:

        metrics_data["last_request"] = None

    return jsonify(metrics_data)


# ============================================================
# ADMIN TOKEN
# Changing the routing mode needs the header  X-Admin-Token.
# The token comes from the environment variable ADMIN_TOKEN
# (a Kubernetes secret on Azure). If ADMIN_TOKEN is not set
# (for example on the local cluster), no token is required.
# ============================================================

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")


def admin_token_ok():
    if not ADMIN_TOKEN:
        return True

    supplied = request.headers.get("X-Admin-Token", "")

    return hmac.compare_digest(supplied, ADMIN_TOKEN)


# ============================================================
# ROUTING MODE SWITCH (for experiments)
#   GET  /admin/mode                       -> current mode
#   POST /admin/mode  {"mode": "round_robin"}  or  {"mode": "agentic"}
# ============================================================

@app.route("/admin/mode", methods=["GET", "POST"])
def admin_mode():

    global ROUTING_MODE

    if request.method == "POST":

        if not admin_token_ok():

            return jsonify({"error": "admin token required"}), 401

        body = request.get_json(silent=True) or {}

        new_mode = body.get("mode")

        if new_mode not in VALID_ROUTING_MODES:

            return jsonify({
                "error": "mode must be one of "
                         + ", ".join(VALID_ROUTING_MODES)
            }), 400

        ROUTING_MODE = new_mode

    return jsonify({"mode": ROUTING_MODE})


# ============================================================
# DASHBOARD
# ============================================================

@app.route("/", methods=["GET"])
def dashboard():

    return get_dashboard_html()


# ============================================================
# ROUTING HELPERS
# ============================================================

def next_round_robin_server():
    """Traditional baseline: rotate through the servers in order."""
    global _round_robin_counter

    with _round_robin_lock:
        index = _round_robin_counter
        _round_robin_counter += 1

    return servers[index % len(servers)][0]


def agentic_choice(profiling_data, resource_metrics_for_decision,
                   tried_servers, attempt):
    """Ask the Decision Agent for a server, hiding servers that are
    already tried for this request or blocked by the Failure Monitor."""
    global latest_decision

    candidates = []

    for server_info in resource_metrics_for_decision:

        info = dict(server_info)

        name = info["server"]

        if (
            name in tried_servers
            or not failure_monitor.is_available(name)
        ):
            info["health"] = 0

        candidates.append(info)

    decision = decision_agent.select_server(
        workload_type=profiling_data["workload_type"],
        traffic_state=profiling_data["traffic_state"],
        resource_metrics=candidates
    )

    # The dashboard shows the FIRST decision of a request. A retry hides
    # the server that just failed, which would otherwise make a healthy
    # server look UNHEALTHY on the Routing tab.
    if attempt == 0:
        latest_decision = decision

    return (
        decision.get("selected_server"),
        decision.get("selected_score", 0.0)
    )


# ============================================================
# COMMON APPLICATION REQUEST PROCESSING
# Only /light, /medium, and /heavy use this function.
# ============================================================

def process_request():

    global request_count
    global latest_profile
    global latest_decision
    global latest_sla

    # Start end-to-end timing as soon as this application
    # request enters the common request-processing function.
    # This includes profiling, resource checks, routing,
    # and the backend request/response round trip.
    request_start_time = time.perf_counter()

    # --------------------------------------------------------
    # 1. Capture incoming request information
    # --------------------------------------------------------

    method = request.method

    endpoint = request.path

    if method == "POST":

        payload_size = request.content_length or 0

    else:

        payload_size = 0


    # --------------------------------------------------------
    # 2. Traffic Collector
    # --------------------------------------------------------

    traffic_data = traffic_collector.request_started(
        method=method,
        endpoint=endpoint,
        payload_size=payload_size
    )


    try:

        # ----------------------------------------------------
        # 3. Traffic Profiling Agent
        # ----------------------------------------------------

        profiling_data = traffic_profiler.profile_request(
            endpoint=endpoint,
            payload_size=payload_size,
            request_rate=traffic_data["request_rate"]
        )

        latest_profile = profiling_data


        with state_lock:
            fallback_request_no = request_count + 1

        request_no = request.args.get(
            "user",
            fallback_request_no
        )


        log(
            f"Request #{request_no} | "
            f"Method: {method} | "
            f"Endpoint: {endpoint} | "
            f"Payload: {payload_size} bytes | "
            f"Rate: {traffic_data['request_rate']} req/s | "
            f"Active: {traffic_data['active_requests']} | "
            f"Workload: {profiling_data['workload_type']} | "
            f"Traffic: {profiling_data['traffic_state']} | "
            f"Variance: {profiling_data['rate_variance']}"
        )


        # ----------------------------------------------------
        # 4. Resource Monitoring Agent
        # ----------------------------------------------------

        # Get resource information only once.
        resource_data = resource_monitor.get_all_metrics()


        # The monitoring agent returns a dictionary:
        #
        # {
        #     "Server 1": {...},
        #     "Server 2": {...},
        #     "Server 3": {...}
        # }
        #
        # The Decision Agent expects a list of dictionaries.

        resource_metrics_for_decision = []


        for server_name, server_metrics in resource_data.items():

            server_info = server_metrics.copy()

            server_info["server"] = server_name

            resource_metrics_for_decision.append(server_info)


        # ----------------------------------------------------
        # 5. Route, forward, and retry on failure
        # ----------------------------------------------------

        # Read the body once so it can be re-sent on a retry.
        request_body = request.get_data()

        tried_servers = set()
        last_server = None
        last_error = "No healthy backend server available"

        mode = ROUTING_MODE

        # Round-robin is a traditional balancer: one attempt, no retry.
        max_attempts = MAX_ATTEMPTS if mode == "agentic" else 1

        for attempt in range(max_attempts):

            # ------------------------------------------------
            # 5a. Choose a server (agentic or round-robin)
            # ------------------------------------------------

            if mode == "round_robin":

                selected_server = next_round_robin_server()

                selected_score = 0.0

            else:

                selected_server, selected_score = agentic_choice(
                    profiling_data,
                    resource_metrics_for_decision,
                    tried_servers,
                    attempt
                )

            selected_url = None

            for server_name, server_url in servers:

                if server_name == selected_server:

                    selected_url = server_url

                    break

            if selected_url is None:

                print(
                    "Decision Agent: "
                    "No healthy backend server available"
                )

                break


            tried_servers.add(selected_server)

            last_server = selected_server


            # ------------------------------------------------
            # 5c. Count the request (once) and log the decision
            # ------------------------------------------------

            with state_lock:

                if attempt == 0:
                    request_count += 1

                server_counts[selected_server] += 1

            log(
                f"Decision Agent ---> {selected_server} | "
                f"Score: {selected_score} | Attempt: {attempt + 1}"
            )

            update_server_activity(
                selected_server, delta=1, latency_ms=None
            )


            # ------------------------------------------------
            # 5d. Forward to the selected backend
            # ------------------------------------------------

            target_url = f"{selected_url}{endpoint}"

            try:

                backend_start_time = time.perf_counter()

                backend_response = http.request(
                    method=method,
                    url=target_url,
                    params=request.args,
                    data=request_body,
                    timeout=BACKEND_TIMEOUT
                )

                backend_latency_ms = (
                    time.perf_counter() - backend_start_time
                ) * 1000

                # A 5xx reply means the backend itself failed.
                if backend_response.status_code >= 500:

                    raise RuntimeError(
                        f"HTTP {backend_response.status_code}"
                    )


                # ---------------- SUCCESS ----------------

                if mode == "agentic":
                    failure_monitor.record_success(selected_server)

                end_to_end_latency_ms = (
                    time.perf_counter() - request_start_time
                ) * 1000

                log(
                    f"Backend latency: {backend_latency_ms:.2f} ms | "
                    f"End-to-end latency: "
                    f"{end_to_end_latency_ms:.2f} ms"
                )

                update_server_activity(
                    selected_server, delta=0,
                    latency_ms=round(end_to_end_latency_ms, 2)
                )

                # 500 ms applies to end-to-end latency, including
                # the time lost on a failed first attempt.
                sla_result = sla_agent.evaluate(
                    end_to_end_latency_ms,
                    selected_server
                )

                latest_sla = sla_result

                log(
                    f"SLA Reflection ---> "
                    f"{sla_result['status']} | "
                    f"Latency: {sla_result['actual_latency_ms']} ms | "
                    f"Limit: {sla_result['sla_limit_ms']} ms"
                )

                memory.store_experience(
                    workload_type=profiling_data["workload_type"],
                    traffic_state=profiling_data["traffic_state"],
                    selected_server=selected_server,
                    actual_latency_ms=sla_result["actual_latency_ms"],
                    sla_limit_ms=sla_result["sla_limit_ms"],
                    sla_status=sla_result["status"]
                )

                return (
                    backend_response.text,
                    backend_response.status_code
                )


            except Exception as error:

                # ---------------- FAILURE ----------------

                last_error = str(error)

                print(
                    f"Backend failure on {selected_server} "
                    f"(attempt {attempt + 1}): {error}"
                )

                if mode == "agentic":
                    failure_monitor.record_failure(
                        selected_server, error
                    )

                # Failures are handled by the Failure Monitor, not by
                # Agent Memory. Storing a failed attempt as SLA_VIOLATED
                # would lower this server's history score, and the router
                # could then avoid it forever, even after it recovered.

                # Go round the loop: retry on another server.


            finally:

                # Decrement exactly once per attempt.
                update_server_activity(
                    selected_server, delta=-1, latency_ms=None
                )


        # ----------------------------------------------------
        # 6. Every attempt failed (or no server was available).
        #    The request counts as ONE failed SLA request.
        # ----------------------------------------------------

        final_latency_ms = (
            time.perf_counter() - request_start_time
        ) * 1000

        sla_result = sla_agent.evaluate(
            final_latency_ms,
            last_server,
            failed=True
        )

        latest_sla = sla_result

        return (
            f"Backend server unavailable: {last_error}",
            503
        )


    finally:

        # Every request_started() call must have one matching
        # request_finished() call.

        traffic_collector.request_finished()


# ============================================================
# ACTUAL APPLICATION ENDPOINTS
# These are the only application endpoints counted by the
# Traffic Collector.
# ============================================================

@app.route(
    "/light",
    methods=["GET"]
)
def light_request():

    return process_request()


@app.route(
    "/medium",
    methods=["POST"]
)
def medium_request():

    return process_request()


@app.route(
    "/heavy",
    methods=["POST"]
)
def heavy_request():

    return process_request()


# ============================================================
# BACKUP LIST (used by the dashboard "Backups" tab)
#   GET /admin/backups
# Reads the .meta.json files written by db_backup.py, so it does
# not need to open the database or re-check every checksum.
# ============================================================

@app.route("/admin/backups", methods=["GET"])
def admin_backups():

    import json

    try:
        import db_backup

        backup_dir = db_backup.BACKUP_DIR

        files = db_backup._backup_files()

    except Exception as error:

        return jsonify({
            "error": str(error),
            "count": 0,
            "backups": []
        }), 500

    backups = []

    # Newest first
    for path in reversed(files):

        name = os.path.basename(path)

        try:
            with open(path + ".meta.json", "r", encoding="utf-8") as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}

        try:
            size_bytes = os.path.getsize(path)
        except OSError:
            size_bytes = None

        backups.append({
            "name": name,
            "created_at": meta.get("created", "-"),
            "rows": meta.get("rows"),
            "size_bytes": size_bytes,
            "sha256": meta.get("sha256", "")
        })

    return jsonify({
        "directory": backup_dir,
        "count": len(backups),
        "backups": backups
    })


# ============================================================
# EXPERIMENT GRAPHS (used by the dashboard "Results" tab)
#   GET /results/<file name>
# The PNG files are read from RESULTS_DIR on the persistent
# volume, so they survive pod restarts.
# ============================================================

RESULTS_DIR = os.environ.get("RESULTS_DIR", "/app/data/results")

ALLOWED_RESULT_FILES = (
    "1_sla_compliance.png",
    "2_p95_latency.png",
    "3_failed_requests.png",
    "4_requests_per_server_slow.png",
    "all_results.png"
)


@app.route("/results/<path:filename>", methods=["GET"])
def results_file(filename):

    if filename not in ALLOWED_RESULT_FILES:
        return jsonify({"error": "unknown result file"}), 404

    if not os.path.isfile(os.path.join(RESULTS_DIR, filename)):
        return jsonify({"error": "graph not found"}), 404

    response = send_from_directory(RESULTS_DIR, filename)
    response.headers["Cache-Control"] = "no-store"
    return response


# ============================================================
# START LOAD BALANCER
# ============================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=False
    )