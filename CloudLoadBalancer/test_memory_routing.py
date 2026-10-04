from decision_routing_agent import DecisionRoutingAgent
from agent_memory import AgentMemory


# ---------------------------------------------------------
# 1. Create Agent Memory
# ---------------------------------------------------------

memory = AgentMemory()


# ---------------------------------------------------------
# 2. Add previous routing experiences
# ---------------------------------------------------------

# Server 1 failed SLA twice
memory.store_experience(
    workload_type="HEAVY_COMPUTE",
    traffic_state="HIGH_VOLUME",
    selected_server="Server 1",
    actual_latency_ms=700,
    sla_limit_ms=500,
    sla_status="SLA_VIOLATED"
)

memory.store_experience(
    workload_type="HEAVY_COMPUTE",
    traffic_state="HIGH_VOLUME",
    selected_server="Server 1",
    actual_latency_ms=650,
    sla_limit_ms=500,
    sla_status="SLA_VIOLATED"
)


# Server 2 satisfied SLA twice
memory.store_experience(
    workload_type="HEAVY_COMPUTE",
    traffic_state="HIGH_VOLUME",
    selected_server="Server 2",
    actual_latency_ms=300,
    sla_limit_ms=500,
    sla_status="SLA_MET"
)

memory.store_experience(
    workload_type="HEAVY_COMPUTE",
    traffic_state="HIGH_VOLUME",
    selected_server="Server 2",
    actual_latency_ms=350,
    sla_limit_ms=500,
    sla_status="SLA_MET"
)


# ---------------------------------------------------------
# 3. Create Decision Agent
# ---------------------------------------------------------

decision_agent = DecisionRoutingAgent()


# ---------------------------------------------------------
# 4. Connect Agent Memory
# ---------------------------------------------------------

decision_agent.set_memory(memory)


# ---------------------------------------------------------
# 5. Test memory scores
# ---------------------------------------------------------

print("\nHistorical Memory Scores:")

for server in ["Server 1", "Server 2", "Server 3"]:

    score = decision_agent.memory_score(
        server,
        "HEAVY_COMPUTE",
        "HIGH_VOLUME"
    )

    print(
        server,
        "->",
        score
    )


# ---------------------------------------------------------
# 6. Test complete routing decision
# ---------------------------------------------------------

resource_metrics = [

    {
        "server": "Server 1",
        "cpu_percent": 20,
        "memory_percent": 30,
        "active_connections": 10,
        "latency_ms": 200,
        "health": 1,
        "restart_count": 0
    },

    {
        "server": "Server 2",
        "cpu_percent": 20,
        "memory_percent": 30,
        "active_connections": 10,
        "latency_ms": 200,
        "health": 1,
        "restart_count": 0
    },

    {
        "server": "Server 3",
        "cpu_percent": 20,
        "memory_percent": 30,
        "active_connections": 10,
        "latency_ms": 200,
        "health": 1,
        "restart_count": 0
    }
]


decision = decision_agent.select_server(
    workload_type="HEAVY_COMPUTE",
    traffic_state="HIGH_VOLUME",
    resource_metrics=resource_metrics
)


# ---------------------------------------------------------
# 7. Display result
# ---------------------------------------------------------

print("\nRouting Decision:")
print(decision)

print("\nServer Scores:")

for result in decision["server_scores"]:

    print(
        result["server"],
        "->",
        result["score"],
        "| Historical Memory:",
        result["historical_memory_score"]
    )