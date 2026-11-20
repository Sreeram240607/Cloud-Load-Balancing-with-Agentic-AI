from resource_monitoring_agent import ResourceMonitoringAgent
from decision_routing_agent import DecisionRoutingAgent


# ============================================================
# INITIALIZE AGENTS
# ============================================================

resource_agent = ResourceMonitoringAgent()
decision_agent = DecisionRoutingAgent()

print("\n" + "=" * 80)
print("KUBERNETES RESOURCE MONITORING + DECISION ROUTING TEST")
print("=" * 80)


# ============================================================
# GET LIVE KUBERNETES METRICS
# ============================================================

resource_metrics_dict = resource_agent.get_all_metrics()


# ============================================================
# CONVERT DICTIONARY TO LIST
# REQUIRED BY DECISION ROUTING AGENT
# ============================================================

resource_metrics = list(resource_metrics_dict.values())


print("\nLIVE KUBERNETES RESOURCE METRICS")
print("-" * 80)

for server in resource_metrics:
    print(
        f"{server['server']} | "
        f"CPU: {server['cpu_percent']:.2f}% | "
        f"Memory: {server['memory_percent']:.2f}% | "
        f"Active: {server['active_connections']} | "
        f"Latency: {server['latency_ms']} ms | "
        f"Health: {server['health']} | "
        f"Restarts: {server['restart_count']}"
    )


# ============================================================
# SAMPLE TRAFFIC PROFILE
# ============================================================
# We are testing the Decision Agent independently.
# Later these values will come from the Traffic Profiling Agent.

workload_type = "MEDIUM_LOGIC"
traffic_state = "NORMAL"


print("\nTRAFFIC PROFILE")
print("-" * 80)
print(f"Workload Type : {workload_type}")
print(f"Traffic State : {traffic_state}")


# ============================================================
# DECISION ROUTING
# ============================================================

decision = decision_agent.select_server(
    workload_type=workload_type,
    traffic_state=traffic_state,
    resource_metrics=resource_metrics
)


# ============================================================
# DISPLAY SERVER SCORES
# ============================================================

print("\nSERVER SCORES")
print("-" * 80)

for server in decision["server_scores"]:

    print(
        f"{server['server']} | "
        f"Score: {server['score']:.4f} | "
        f"Status: {server['status']}"
    )

    if server["status"] == "HEALTHY":
        print(
            f"   CPU Score        : {server['cpu_score']:.4f}\n"
            f"   Memory Score     : {server['memory_score']:.4f}\n"
            f"   Connection Score : {server['connection_score']:.4f}\n"
            f"   Latency Score    : {server['latency_score']:.4f}\n"
            f"   Workload Score   : {server['workload_score']:.4f}\n"
            f"   Traffic Score    : {server['traffic_score']:.4f}\n"
            f"   Historical Score : {server['historical_memory_score']:.4f}\n"
            f"   Restart Score    : {server['restart_score']:.4f}"
        )


# ============================================================
# FINAL DECISION
# ============================================================

print("\nFINAL ROUTING DECISION")
print("=" * 80)

print(f"Selected Server : {decision['selected_server']}")
print(f"Selected Score  : {decision['selected_score']:.4f}")
print(f"Decision        : {decision['decision']}")

print("=" * 80)