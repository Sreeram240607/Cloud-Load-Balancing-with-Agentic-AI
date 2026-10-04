from sla_reflection_agent import SLAReflectionAgent
from agent_memory import AgentMemory


# Create the agents
sla_agent = SLAReflectionAgent()
memory = AgentMemory()


# Simulate a completed request
workload_type = "HEAVY_COMPUTE"
traffic_state = "HIGH_VOLUME"
selected_server = "Server 2"
actual_latency_ms = 650


# Step 1: SLA Reflection
sla_result = sla_agent.evaluate(actual_latency_ms)

print("SLA Reflection Result:")
print(sla_result)


# Step 2: Store the result in Agent Memory
memory.store_experience(
    workload_type=workload_type,
    traffic_state=traffic_state,
    selected_server=selected_server,
    actual_latency_ms=sla_result["actual_latency_ms"],
    sla_limit_ms=sla_result["sla_limit_ms"],
    sla_status=sla_result["status"]
)


# Step 3: Display memory
print("\nAgent Memory:")

for experience in memory.get_all_experiences():
    print(experience)