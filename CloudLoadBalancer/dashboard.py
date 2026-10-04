# ============================================================
# DASHBOARD HTML
# ============================================================
# This file contains only the dashboard interface.
# Flask serves this HTML through get_dashboard_html().
# ============================================================

DASHBOARD_HTML = r"""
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

        .decision-table {
            background: rgba(255,255,255,.05);
            border-radius: 10px;
            overflow: hidden;
        }

        .decision-highlight {
            color: #facc15;
            font-weight: bold;
        }

        .score-healthy {
            color: #4ade80;
            font-weight: bold;
        }

        /* ================================================= */
        /* SLA + MEMORY STYLES */
        /* ================================================= */

        .sla-table,
        .memory-table {
            background: rgba(255,255,255,.05);
            border-radius: 10px;
            overflow: hidden;
        }

        .sla-met {
            color: #4ade80;
            font-weight: bold;
        }

        .sla-violated {
            color: #ef4444;
            font-weight: bold;
        }

        .memory-highlight {
            color: #c084fc;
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

        </tr>

    </table>


    <!-- ================================================= -->
    <!-- DECISION / ROUTING AGENT -->
    <!-- ================================================= -->

    <h2>🤖 Decision / Routing Agent</h2>

    <table>

        <tr>
            <td class="label">Selected Server</td>
            <td class="value decision-highlight" id="selectedServer">-</td>
        </tr>

        <tr>
            <td class="label">Selected Score</td>
            <td class="value decision-highlight" id="selectedScore">-</td>
        </tr>

        <tr>
            <td class="label">Decision Status</td>
            <td class="value" id="decisionStatus">-</td>
        </tr>

    </table>


    <table class="decision-table">

        <tr>
            <th>Server</th>
            <th>Decision Score</th>
            <th>Status</th>
        </tr>

        <tr>
            <td class="server">Server 1</td>
            <td id="decisionScore1">-</td>
            <td id="decisionStatus1">-</td>
        </tr>

        <tr>
            <td class="server">Server 2</td>
            <td id="decisionScore2">-</td>
            <td id="decisionStatus2">-</td>
        </tr>

        <tr>
            <td class="server">Server 3</td>
            <td id="decisionScore3">-</td>
            <td id="decisionStatus3">-</td>
        </tr>

    </table>


    <!-- ================================================= -->
    <!-- SLA REFLECTION AGENT -->
    <!-- ================================================= -->

    <h2>📈 SLA Reflection Agent</h2>

    <table class="sla-table">

        <tr>
            <td class="label">SLA Limit</td>
            <td class="value" id="slaLimit">-</td>
        </tr>

        <tr>
            <td class="label">Last Actual Latency</td>
            <td class="value" id="lastActualLatency">-</td>
        </tr>

        <tr>
            <td class="label">Last SLA Status</td>
            <td class="value" id="lastSlaStatus">-</td>
        </tr>

        <tr>
            <td class="label">Total Requests Evaluated</td>
            <td class="value" id="slaTotalRequests">0</td>
        </tr>

        <tr>
            <td class="label">SLA Met</td>
            <td class="value sla-met" id="slaMet">0</td>
        </tr>

        <tr>
            <td class="label">SLA Violated</td>
            <td class="value sla-violated" id="slaViolated">0</td>
        </tr>

        <tr>
            <td class="label">SLA Compliance</td>
            <td class="value" id="slaCompliance">0 %</td>
        </tr>

        <tr>
            <td class="label">Average Latency</td>
            <td class="value" id="slaAverageLatency">0 ms</td>
        </tr>

    </table>


    <!-- ================================================= -->
    <!-- AGENT MEMORY -->
    <!-- ================================================= -->

    <h2>🧠 Agent Memory</h2>

    <table class="memory-table">

        <tr>
            <td class="label">Total Experiences Stored</td>
            <td class="value memory-highlight" id="memorySize">0</td>
        </tr>

    </table>


    <table class="memory-table">

        <tr>

            <th>Server</th>
            <th>Experiences</th>
            <th>SLA Met</th>
            <th>SLA Violated</th>
            <th>Compliance</th>
            <th>Average Latency</th>

        </tr>


        <tr>

            <td class="server">Server 1</td>

            <td id="memoryRequests1">0</td>

            <td id="memoryMet1">0</td>

            <td id="memoryViolated1">0</td>

            <td id="memoryCompliance1">0 %</td>

            <td id="memoryLatency1">0 ms</td>

        </tr>


        <tr>

            <td class="server">Server 2</td>

            <td id="memoryRequests2">0</td>

            <td id="memoryMet2">0</td>

            <td id="memoryViolated2">0</td>

            <td id="memoryCompliance2">0 %</td>

            <td id="memoryLatency2">0 ms</td>

        </tr>


        <tr>

            <td class="server">Server 3</td>

            <td id="memoryRequests3">0</td>

            <td id="memoryMet3">0</td>

            <td id="memoryViolated3">0</td>

            <td id="memoryCompliance3">0 %</td>

            <td id="memoryLatency3">0 ms</td>

        </tr>

    </table>


    <div class="footer">
        Dynamic Cloud Load Balancer | Agentic AI Traffic Routing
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
            // DECISION / ROUTING AGENT
            // =================================================

            if (data.latest_decision) {

                const decision =
                    data.latest_decision;


                document.getElementById("selectedServer").innerText =
                    decision.selected_server || "-";


                document.getElementById("selectedScore").innerText =
                    decision.selected_score !== undefined
                        ? Number(decision.selected_score).toFixed(4)
                        : "-";


                document.getElementById("decisionStatus").innerText =
                    decision.decision || "-";


                if (decision.server_scores) {

                    decision.server_scores.forEach(result => {

                        const server =
                            result.server;


                        const scoreId = {

                            "Server 1": "decisionScore1",
                            "Server 2": "decisionScore2",
                            "Server 3": "decisionScore3"

                        }[server];


                        const statusId = {

                            "Server 1": "decisionStatus1",
                            "Server 2": "decisionStatus2",
                            "Server 3": "decisionStatus3"

                        }[server];


                        if (scoreId && statusId) {

                            document.getElementById(scoreId).innerText =
                                Number(result.score).toFixed(4);


                            document.getElementById(statusId).innerText =
                                result.status || "-";

                        }

                    });

                }

            }


            // =================================================
            // SLA REFLECTION AGENT
            // =================================================

            if (data.latest_sla) {

                const sla =
                    data.latest_sla;


                document.getElementById("slaLimit").innerText =
                    (sla.sla_limit_ms !== undefined
                        ? sla.sla_limit_ms
                        : "-") + " ms";


                document.getElementById("lastActualLatency").innerText =
                    (sla.actual_latency_ms !== undefined
                        ? Number(sla.actual_latency_ms).toFixed(2)
                        : "-") + " ms";


                const slaStatus =
                    sla.status || "-";


                document.getElementById("lastSlaStatus").innerText =
                    slaStatus;


                document.getElementById("lastSlaStatus").className =
                    slaStatus === "SLA_MET"
                        ? "value sla-met"
                        : slaStatus === "SLA_VIOLATED"
                            ? "value sla-violated"
                            : "value";

            }


            if (data.sla_statistics) {

                const stats =
                    data.sla_statistics;


                document.getElementById("slaTotalRequests").innerText =
                    stats.total_requests ?? 0;


                document.getElementById("slaMet").innerText =
                    stats.sla_met ?? 0;


                document.getElementById("slaViolated").innerText =
                    stats.sla_violated ?? 0;


                document.getElementById("slaCompliance").innerText =
                    Number(
                        stats.compliance_percentage ?? 0
                    ).toFixed(2) + " %";


                document.getElementById("slaAverageLatency").innerText =
                    Number(
                        stats.average_latency_ms ?? 0
                    ).toFixed(2) + " ms";

            }


            // =================================================
            // AGENT MEMORY
            // =================================================

            document.getElementById("memorySize").innerText =
                data.memory_size ?? 0;


            if (data.memory_server_statistics) {

                const memoryStats =
                    data.memory_server_statistics;


                const serverIds = {

                    "Server 1": "1",
                    "Server 2": "2",
                    "Server 3": "3"

                };


                Object.keys(serverIds).forEach(server => {

                    const stats =
                        memoryStats[server];


                    if (!stats) {
                        return;
                    }


                    const id =
                        serverIds[server];


                    document.getElementById(
                        "memoryRequests" + id
                    ).innerText =
                        stats.total_requests ?? 0;


                    document.getElementById(
                        "memoryMet" + id
                    ).innerText =
                        stats.sla_met ?? 0;


                    document.getElementById(
                        "memoryViolated" + id
                    ).innerText =
                        stats.sla_violated ?? 0;


                    document.getElementById(
                        "memoryCompliance" + id
                    ).innerText =
                        Number(
                            stats.compliance_percentage ?? 0
                        ).toFixed(2) + " %";


                    document.getElementById(
                        "memoryLatency" + id
                    ).innerText =
                        Number(
                            stats.average_latency_ms ?? 0
                        ).toFixed(2) + " ms";

                });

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


def get_dashboard_html():
    """Return the dashboard HTML page."""
    return DASHBOARD_HTML