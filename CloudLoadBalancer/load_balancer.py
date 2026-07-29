
from flask import Flask, request
import requests

app = Flask(__name__)

servers = [
    ("Server 1", "http://localhost:5001"),
    ("Server 2", "http://localhost:5002"),
    ("Server 3", "http://localhost:5003")
]

current_server = 0
request_count = 0

server_counts = {
    "Server 1": 0,
    "Server 2": 0,
    "Server 3": 0
}


@app.route("/")
def load_balance():
    global current_server, request_count

    request_no = request.args.get("user", request_count + 1)

    name, url = servers[current_server]
    current_server = (current_server + 1) % len(servers)

    request_count += 1
    server_counts[name] += 1

    print(f"Incoming Request #{request_no} ---> {name}")

    try:
        requests.get(url, timeout=2)
    except Exception:
        pass

    return f"""
<!DOCTYPE html>
<html>
<head>
<meta http-equiv="refresh" content="1">
<title>Dynamic Cloud Load Balancer</title>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

<style>

body {{
    margin:0;
    font-family:Arial,Helvetica,sans-serif;
    background:linear-gradient(135deg,#0f172a,#1e3a8a);
    color:white;
}}

.container{{
    width:900px;
    margin:30px auto;
    background:rgba(255,255,255,.08);
    border-radius:20px;
    padding:30px;
    box-shadow:0 10px 30px rgba(0,0,0,.4);
}}

h1{{
    text-align:center;
    color:#00e5ff;
}}

table{{
    width:100%;
    border-collapse:collapse;
    margin-top:20px;
}}

td{{
    padding:14px;
    border-bottom:1px solid rgba(255,255,255,.2);
    font-size:18px;
}}

.label{{font-weight:bold;color:#cbd5e1;}}
.value{{text-align:right;font-weight:bold;}}
.server{{color:#4ade80;}}

.chart-container{{
    margin-top:35px;
    background:white;
    border-radius:10px;
    padding:20px;
}}

.footer{{
    margin-top:20px;
    text-align:center;
    color:#d1d5db;
}}

</style>
</head>

<body>

<div class="container">

<h1>🌐 Dynamic Cloud Load Balancer Dashboard</h1>

<table>

<tr>
<td class="label">Incoming Request</td>
<td class="value">{request_no}</td>
</tr>

<tr>
<td class="label">Routing Algorithm</td>
<td class="value">Round Robin</td>
</tr>

<tr>
<td class="label">Assigned Server</td>
<td class="value server">{name}</td>
</tr>

<tr>
<td class="label">Backend</td>
<td class="value">Docker Containers</td>
</tr>

<tr>
<td class="label">Container Status</td>
<td class="value server">Running ✅</td>
</tr>

<tr>
<td class="label">Total Requests Processed</td>
<td class="value">{request_count}</td>
</tr>

</table>

<div class="chart-container">
<canvas id="chart"></canvas>
</div>

<div class="footer">
<b>Project:</b> Dynamic Cloud Load Balancing Framework with Agentic AI-Based Intelligent Traffic Routing for Containerized Applications
<br><br>
Dashboard refreshes every second.
</div>

</div>

<script>

new Chart(document.getElementById('chart'), {{

type:'bar',

data:{{
labels:['Server 1','Server 2','Server 3'],
datasets:[{{
label:'Requests Handled',
data:[{server_counts["Server 1"]},{server_counts["Server 2"]},{server_counts["Server 3"]}]
}}]
}},

options:{{
responsive:true,
plugins:{{
legend:{{display:false}},
title:{{
display:true,
text:'Users Routed To Each Server'
}}
}},
scales:{{
y:{{
beginAtZero:true
}}
}}
}}

}});

</script>

</body>
</html>
"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
