from flask import Flask, request, jsonify
import time
import requests

from traffic_collector import TrafficCollector
from traffic_profiling_agent import TrafficProfilingAgent
from resource_monitoring_agent import ResourceMonitoringAgent
from decision_routing_agent import DecisionRoutingAgent
from sla_reflection_agent import SLAReflectionAgent
from agent_memory import AgentMemory
from dashboard import get_dashboard_html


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

server_counts = {
    "Server 1": 0,
    "Server 2": 0,
    "Server 3": 0
}


# ============================================================
# AGENTS
# ============================================================

traffic_collector = TrafficCollector()
traffic_profiler = TrafficProfilingAgent()
resource_monitor = ResourceMonitoringAgent()
decision_agent = DecisionRoutingAgent()

# SLA Reflection Agent
sla_agent = SLAReflectionAgent()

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
    metrics_data["server_counts"] = server_counts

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
# DASHBOARD
# ============================================================

@app.route("/", methods=["GET"])
def dashboard():

    return get_dashboard_html()


# ============================================================
# COMMON APPLICATION REQUEST PROCESSING
# Only /light, /medium, and /heavy use this function.
# ============================================================

def process_request():

    global request_count
    global latest_profile
    global latest_decision
    global latest_sla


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


        request_no = request.args.get(
            "user",
            request_count + 1
        )


        print(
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
        # 5. Decision / Routing Agent
        # ----------------------------------------------------

        decision = decision_agent.select_server(
            workload_type=profiling_data["workload_type"],
            traffic_state=profiling_data["traffic_state"],
            resource_metrics=resource_metrics_for_decision
        )


        # Save the latest decision for the dashboard.
        latest_decision = decision


        selected_server = decision.get(
            "selected_server"
        )

        selected_score = decision.get(
            "selected_score",
            0.0
        )


        # ----------------------------------------------------
        # 6. Find the selected server URL
        # ----------------------------------------------------

        selected_url = None


        for server_name, server_url in servers:

            if server_name == selected_server:

                selected_url = server_url

                break


        # ----------------------------------------------------
        # 7. Handle the case where no healthy server exists
        # ----------------------------------------------------

        if selected_url is None:

            print(
                "Decision Agent: "
                "No healthy backend server available"
            )

            return (
                "No healthy backend server available",
                503
            )


        # ----------------------------------------------------
        # 8. Count this application request exactly once
        # ----------------------------------------------------

        request_count += 1

        server_counts[selected_server] += 1


        # ----------------------------------------------------
        # 9. Display the routing decision exactly once
        # ----------------------------------------------------

        print(
            f"Decision Agent ---> {selected_server} | "
            f"Score: {selected_score}"
        )


        for server_result in decision.get(
            "server_scores",
            []
        ):

            print(
                f"   {server_result['server']} | "
                f"Score: {server_result['score']} | "
                f"Status: {server_result['status']}"
            )


        # ----------------------------------------------------
        # 10. Update active connection information
        # ----------------------------------------------------

        request_start_time = time.time()


        resource_monitor.update_application_metrics(
            server_name=selected_server,
            active_connections=1,
            latency_ms=0
        )


        # ----------------------------------------------------
        # 11. Forward the request to the selected backend
        # ----------------------------------------------------

        target_url = f"{selected_url}{endpoint}"


        try:

            backend_response = requests.request(
                method=method,
                url=target_url,
                params=request.args,
                data=request.get_data(),
                timeout=2
            )


            # ------------------------------------------------
            # 12. Measure actual backend latency
            # ------------------------------------------------

            latency_ms = (
                time.time() - request_start_time
            ) * 1000


            # ------------------------------------------------
            # 13. Update resource monitoring with latency
            # ------------------------------------------------

            resource_monitor.update_application_metrics(
                server_name=selected_server,
                active_connections=0,
                latency_ms=round(latency_ms, 2)
            )


            # ------------------------------------------------
            # 14. SLA Reflection Agent
            # ------------------------------------------------

            sla_result = sla_agent.evaluate(
                latency_ms,
                selected_server
            )


            # Save latest SLA result
            latest_sla = sla_result


            print(
                f"SLA Reflection ---> "
                f"{sla_result['status']} | "
                f"Latency: {sla_result['actual_latency_ms']} ms | "
                f"Limit: {sla_result['sla_limit_ms']} ms"
            )


            # ------------------------------------------------
            # 15. Store experience in Agent Memory
            # ------------------------------------------------

            memory.store_experience(

                workload_type=profiling_data[
                    "workload_type"
                ],

                traffic_state=profiling_data[
                    "traffic_state"
                ],

                selected_server=selected_server,

                actual_latency_ms=sla_result[
                    "actual_latency_ms"
                ],

                sla_limit_ms=sla_result[
                    "sla_limit_ms"
                ],

                sla_status=sla_result[
                    "status"
                ]
            )


            print(
                f"Agent Memory ---> Experience stored for "
                f"{selected_server}"
            )


            # ------------------------------------------------
            # 16. Return backend response
            # ------------------------------------------------

            return (
                backend_response.text,
                backend_response.status_code
            )


        except Exception as error:

            print(
                f"Backend error: {error}"
            )


            resource_monitor.update_application_metrics(
                server_name=selected_server,
                active_connections=0,
                latency_ms=0
            )


            return (
                "Backend server unavailable",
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
# START LOAD BALANCER
# ============================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=8000,
        debug=False
    )