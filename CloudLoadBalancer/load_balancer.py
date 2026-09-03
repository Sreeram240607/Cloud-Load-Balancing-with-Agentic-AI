from flask import Flask, request, jsonify
import requests


from traffic_collector import TrafficCollector
from traffic_profiling_agent import TrafficProfilingAgent
from resource_monitoring_agent import ResourceMonitoringAgent
from decision_routing_agent import DecisionRoutingAgent
import time


app = Flask(__name__)


# ============================================================
# BACKEND SERVERS
# ============================================================

servers = [
    ("Server 1", "http://localhost:5001"),
    ("Server 2", "http://localhost:5002"),
    ("Server 3", "http://localhost:5003")
]


# ============================================================
# LOAD BALANCER STATE
# ============================================================

current_server = 0
request_count = 0

server_counts = {
    "Server 1": 0,
    "Server 2": 0,
    "Server 3": 0
}


# ============================================================
# TRAFFIC COLLECTOR
# ============================================================

traffic_collector = TrafficCollector()
traffic_profiler = TrafficProfilingAgent()
resource_monitor = ResourceMonitoringAgent()
decision_agent = DecisionRoutingAgent()

latest_profile = {
    "workload_type": "-",
    "traffic_state": "-",
    "rate_variance": 0.0
}

# ============================================================
# METRICS ENDPOINT
# Dashboard uses this to get monitoring information.
# This request is NOT counted as application traffic.
# ============================================================

@app.route("/metrics", methods=["GET"])
def metrics():

    # Traffic Collector metrics
    metrics_data = traffic_collector.get_current_metrics()

    # Server request counts
    metrics_data["server_counts"] = server_counts

    # Traffic Profiling Agent
    metrics_data["workload_type"] = latest_profile["workload_type"]
    metrics_data["traffic_state"] = latest_profile["traffic_state"]
    metrics_data["rate_variance"] = latest_profile["rate_variance"]

    # Resource Monitoring Agent
    try:
        resource_data = resource_monitor.get_all_metrics()
        metrics_data["resource_metrics"] = resource_data
    except Exception as e:
        print("Resource monitoring error:", e)
        metrics_data["resource_metrics"] = {}

    # Last request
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
# This page itself is NOT treated as application traffic.
# ============================================================

@app.route("/", methods=["GET"])
def dashboard():

    return """
    <!DOCTYPE html>

    <html>

    <head>

        <title>Dynamic Cloud Load Balancer</title>

        <style>

            body {
                margin: 0;
                font-family: Arial, Helvetica, sans-serif;
                background: linear-gradient(135deg, #0f172a, #1e3a8a);
                color: white;
            }

            .container {
                width: 1100px;
                margin: 30px auto;
                background: rgba(255,255,255,.08);
                border-radius: 20px;
                padding: 30px;
                box-shadow: 0 10px 30px rgba(0,0,0,.4);
            }

            h1 {
                text-align: center;
                color: #00e5ff;
            }

            h2 {
                margin-top: 35px;
                color: #00e5ff;
                text-align: center;
            }

            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
            }

            th {
                padding: 14px;
                border-bottom: 1px solid rgba(255,255,255,.3);
                font-size: 16px;
                color: #00e5ff;
                text-align: center;
            }

            td {
                padding: 14px;
                border-bottom: 1px solid rgba(255,255,255,.2);
                font-size: 17px;
            }

            .label {
                font-weight: bold;
                color: #cbd5e1;
            }

            .value {
                text-align: right;
                font-weight: bold;
            }

            .server {
                color: #4ade80;
                font-weight: bold;
            }

            .profile {
                color: #00e5ff;
                font-weight: bold;
            }

            .resource-table {
                background: rgba(255,255,255,.05);
                border-radius: 10px;
                overflow: hidden;
            }

            .resource-table td,
            .resource-table th {
                text-align: center;
            }

            .healthy {
                color: #4ade80;
                font-weight: bold;
            }

            .unhealthy {
                color: #ef4444;
                font-weight: bold;
            }

            .footer {
                margin-top: 30px;
                text-align: center;
                color: #d1d5db;
            }

        </style>

    </head>


    <body>

    <div class="container">

        <h1>🌐 Dynamic Cloud Load Balancer Dashboard</h1>


        <!-- ================================================= -->
        <!-- TRAFFIC COLLECTOR -->
        <!-- ================================================= -->

        <h2>📊 Traffic Collector</h2>

        <table>

            <tr>
                <td class="label">Last Request</td>
                <td class="value" id="requestId">-</td>
            </tr>

            <tr>
                <td class="label">HTTP Method</td>
                <td class="value" id="method">-</td>
            </tr>

            <tr>
                <td class="label">Endpoint</td>
                <td class="value server" id="endpoint">-</td>
            </tr>

            <tr>
                <td class="label">Payload Size</td>
                <td class="value" id="payload">-</td>
            </tr>

            <tr>
                <td class="label">Request Rate</td>
                <td class="value" id="rate">-</td>
            </tr>

            <tr>
                <td class="label">Active Requests</td>
                <td class="value" id="active">-</td>
            </tr>

            <tr>
                <td class="label">Total Requests Processed</td>
                <td class="value" id="totalRequests">0</td>
            </tr>

        </table>


        <!-- ================================================= -->
        <!-- TRAFFIC PROFILING AGENT -->
        <!-- ================================================= -->

        <h2>🧠 Traffic Profiling Agent</h2>

        <table>

            <tr>
                <td class="label">Workload Type</td>
                <td class="value profile" id="workloadType">-</td>
            </tr>

            <tr>
                <td class="label">Traffic Profile State</td>
                <td class="value profile" id="trafficState">-</td>
            </tr>

            <tr>
                <td class="label">Rate Variance</td>
                <td class="value profile" id="rateVariance">-</td>
            </tr>

        </table>


        <!-- ================================================= -->
        <!-- RESOURCE MONITORING AGENT -->
        <!-- ================================================= -->

        <h2>🖥️ Resource Monitoring Agent</h2>

        <table class="resource-table">

            <tr>

                <th>Server</th>
                <th>CPU</th>
                <th>Memory</th>
                <th>Memory Usage</th>
                <th>Active</th>
                <th>Latency</th>
                <th>Health</th>
                <th>Restarts</th>
                <th>RX</th>
                <th>TX</th>

            </tr>


            <!-- SERVER 1 -->

            <tr>

                <td class="server">Server 1</td>

                <td id="cpu1">-</td>

                <td id="memory1">-</td>

                <td id="memoryUsage1">-</td>

                <td id="active1">-</td>

                <td id="latency1">-</td>

                <td id="health1">-</td>

                <td id="restart1">-</td>

                <td id="rx1">-</td>

                <td id="tx1">-</td>

            </tr>


            <!-- SERVER 2 -->

            <tr>

                <td class="server">Server 2</td>

                <td id="cpu2">-</td>

                <td id="memory2">-</td>

                <td id="memoryUsage2">-</td>

                <td id="active2">-</td>

                <td id="latency2">-</td>

                <td id="health2">-</td>

                <td id="restart2">-</td>

                <td id="rx2">-</td>

                <td id="tx2">-</td>

            </tr>


            <!-- SERVER 3 -->

            <tr>

                <td class="server">Server 3</td>

                <td id="cpu3">-</td>

                <td id="memory3">-</td>

                <td id="memoryUsage3">-</td>

                <td id="active3">-</td>

                <td id="latency3">-</td>

                <td id="health3">-</td>

                <td id="restart3">-</td>

                <td id="rx3">-</td>

                <td id="tx3">-</td>

            </tr>

        </table>


        <!-- ================================================= -->
        <!-- SYSTEM INFORMATION -->
        <!-- ================================================= -->

        <h2>⚙️ System Information</h2>

        <table>

            <tr>

                <td class="label">Routing Algorithm</td>

                <td class="value">Round Robin</td>

            </tr>

            <tr>

                <td class="label">Backend</td>

                <td class="value">Docker Containers</td>

            </tr>

            <tr>

                <td class="label">Container Status</td>

                <td class="value server">Running ✅</td>

            </tr>

        </table>


        <div class="footer">

            <b>Project:</b>
            Dynamic Cloud Load Balancing Framework with Agentic AI-Based
            Intelligent Traffic Routing for Containerized Applications

            <br><br>

            Dashboard reads monitoring data from the /metrics endpoint.

            <br>

            Traffic Collector + Traffic Profiling Agent +
            Resource Monitoring Agent

        </div>

    </div>


    <script>


    // ========================================================
    // UPDATE DASHBOARD
    // ========================================================

    async function updateDashboard() {

        try {

            const response = await fetch("/metrics");

            const data = await response.json();


            // =================================================
            // TRAFFIC COLLECTOR
            // =================================================

            document.getElementById("totalRequests").innerText =
                data.total_requests;


            document.getElementById("active").innerText =
                data.active_requests;


            document.getElementById("rate").innerText =
                data.request_rate.toFixed(2) + " req/s";


            // =================================================
            // LAST REQUEST
            // =================================================

            if (data.last_request) {

                document.getElementById("requestId").innerText =
                    data.last_request.request_id;

                document.getElementById("method").innerText =
                    data.last_request.method;

                document.getElementById("endpoint").innerText =
                    data.last_request.endpoint;

                document.getElementById("payload").innerText =
                    data.last_request.payload_size + " bytes";

            }


            // =================================================
            // TRAFFIC PROFILING AGENT
            // =================================================

            if (data.workload_type) {

                document.getElementById("workloadType").innerText =
                    data.workload_type;

            }


            if (data.traffic_state) {

                document.getElementById("trafficState").innerText =
                    data.traffic_state;

            }


            if (data.rate_variance !== undefined) {

                document.getElementById("rateVariance").innerText =
                    data.rate_variance;

            }


            // =================================================
            // RESOURCE MONITORING AGENT
            // =================================================

            if (data.resource_metrics) {


                // ---------------------------------------------
                // SERVER 1
                // ---------------------------------------------

                if (data.resource_metrics["Server 1"]) {

                    const r1 =
                        data.resource_metrics["Server 1"];

                    document.getElementById("cpu1").innerText =
                        r1.cpu_percent.toFixed(2) + " %";

                    document.getElementById("memory1").innerText =
                        r1.memory_percent.toFixed(2) + " %";

                    document.getElementById("memoryUsage1").innerText =
                        r1.memory_usage_mb.toFixed(2) + " MB";

                    document.getElementById("active1").innerText =
                        r1.active_connections;

                    document.getElementById("latency1").innerText =
                        r1.latency_ms + " ms";

                    document.getElementById("health1").innerText =
                        r1.health === 1
                            ? "Ready ✅"
                            : "Unhealthy ❌";

                    document.getElementById("health1").className =
                        r1.health === 1
                            ? "healthy"
                            : "unhealthy";

                    document.getElementById("restart1").innerText =
                        r1.restart_count;

                    document.getElementById("rx1").innerText =
                        r1.network_rx_mb.toFixed(2) + " MB";

                    document.getElementById("tx1").innerText =
                        r1.network_tx_mb.toFixed(2) + " MB";

                }


                // ---------------------------------------------
                // SERVER 2
                // ---------------------------------------------

                if (data.resource_metrics["Server 2"]) {

                    const r2 =
                        data.resource_metrics["Server 2"];

                    document.getElementById("cpu2").innerText =
                        r2.cpu_percent.toFixed(2) + " %";

                    document.getElementById("memory2").innerText =
                        r2.memory_percent.toFixed(2) + " %";

                    document.getElementById("memoryUsage2").innerText =
                        r2.memory_usage_mb.toFixed(2) + " MB";

                    document.getElementById("active2").innerText =
                        r2.active_connections;

                    document.getElementById("latency2").innerText =
                        r2.latency_ms + " ms";

                    document.getElementById("health2").innerText =
                        r2.health === 1
                            ? "Ready ✅"
                            : "Unhealthy ❌";

                    document.getElementById("health2").className =
                        r2.health === 1
                            ? "healthy"
                            : "unhealthy";

                    document.getElementById("restart2").innerText =
                        r2.restart_count;

                    document.getElementById("rx2").innerText =
                        r2.network_rx_mb.toFixed(2) + " MB";

                    document.getElementById("tx2").innerText =
                        r2.network_tx_mb.toFixed(2) + " MB";

                }


                // ---------------------------------------------
                // SERVER 3
                // ---------------------------------------------

                if (data.resource_metrics["Server 3"]) {

                    const r3 =
                        data.resource_metrics["Server 3"];

                    document.getElementById("cpu3").innerText =
                        r3.cpu_percent.toFixed(2) + " %";

                    document.getElementById("memory3").innerText =
                        r3.memory_percent.toFixed(2) + " %";

                    document.getElementById("memoryUsage3").innerText =
                        r3.memory_usage_mb.toFixed(2) + " MB";

                    document.getElementById("active3").innerText =
                        r3.active_connections;

                    document.getElementById("latency3").innerText =
                        r3.latency_ms + " ms";

                    document.getElementById("health3").innerText =
                        r3.health === 1
                            ? "Ready ✅"
                            : "Unhealthy ❌";

                    document.getElementById("health3").className =
                        r3.health === 1
                            ? "healthy"
                            : "unhealthy";

                    document.getElementById("restart3").innerText =
                        r3.restart_count;

                    document.getElementById("rx3").innerText =
                        r3.network_rx_mb.toFixed(2) + " MB";

                    document.getElementById("tx3").innerText =
                        r3.network_tx_mb.toFixed(2) + " MB";

                }

            }

        }

        catch (error) {

            console.log(
                "Dashboard metrics error:",
                error
            );

        }

    }


    // ========================================================
    // REFRESH DASHBOARD EVERY SECOND
    // ========================================================

    setInterval(
        updateDashboard,
        1000
    );


    // Initial update

    updateDashboard();


    </script>


    </body>

    </html>
    """


# ============================================================
# COMMON REQUEST PROCESSING FUNCTION
# Only actual application endpoints use this function.
# ============================================================

def process_request():

    global current_server
    global request_count
    global latest_profile


    # --------------------------------------------------------
    # Capture request information
    # --------------------------------------------------------

    method = request.method

    endpoint = request.path


    if request.method == "POST":

        payload_size = request.content_length or 0

    else:

        payload_size = 0


    # --------------------------------------------------------
    # TRAFFIC COLLECTOR
    # --------------------------------------------------------

    traffic_data = traffic_collector.request_started(

        method=method,

        endpoint=endpoint,

        payload_size=payload_size

    )

    profiling_data = traffic_profiler.profile_request(
        endpoint=endpoint,
        payload_size=payload_size,
        request_rate=traffic_data["request_rate"]
    )

    latest_profile = profiling_data


    # --------------------------------------------------------
    # REQUEST NUMBER
    # --------------------------------------------------------

    request_no = request.args.get(

        "user",

        request_count + 1

    )


    # --------------------------------------------------------
    # DISPLAY COLLECTED TRAFFIC INFORMATION
    # --------------------------------------------------------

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


    # --------------------------------------------------------
    # ROUND ROBIN ROUTING
    # --------------------------------------------------------

    name, url = servers[current_server]


    current_server = (

        current_server + 1

    ) % len(servers)


    request_count += 1

    server_counts[name] += 1


    print(

        f"Incoming Request #{request_no} ---> {name}"

    )

    request_start_time = time.time()

    resource_monitor.update_application_metrics(
        server_name=name,
        active_connections=1,
        latency_ms=0
    )


    # --------------------------------------------------------
    # FORWARD REQUEST TO BACKEND
    # --------------------------------------------------------

    target_url = f"{url}{request.path}"


    try:

        backend_response = requests.request(
            method=method,
            url=target_url,
            params=request.args,
            data=request.get_data(),
            timeout=2
        )

        latency_ms = (
            time.time() - request_start_time
        ) * 1000

        resource_monitor.update_application_metrics(
            server_name=name,
            active_connections=0,
            latency_ms=round(latency_ms, 2)
        )

        return (
            backend_response.text,
            backend_response.status_code
        )


    except Exception as e:

        resource_monitor.update_application_metrics(
            server_name=name,
            active_connections=0,
            latency_ms=0
        )

        print(
            f"Backend error: {e}"
        )

        return (
            "Backend server unavailable",
            503
        )


    finally:

        traffic_collector.request_finished()


# ============================================================
# ACTUAL APPLICATION ENDPOINTS
# These are the ONLY requests entering the Traffic Collector.
# ============================================================

@app.route("/light", methods=["GET"])
def light_request():

    return process_request()


@app.route("/medium", methods=["POST"])
def medium_request():

    return process_request()


@app.route("/heavy", methods=["POST"])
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