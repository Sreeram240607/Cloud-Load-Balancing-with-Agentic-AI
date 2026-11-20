
from decision_routing_agent import DecisionRoutingAgent


class FakeMemory:
    def __init__(self, experiences):
        self.experiences = experiences

    def get_condition_experiences(self, workload_type, traffic_state):
        return [
            e for e in self.experiences
            if e["workload_type"] == workload_type
            and e["traffic_state"] == traffic_state
        ]


def make_experience(status):
    return {
        "workload_type": "MEDIUM_LOGIC",
        "traffic_state": "NORMAL",
        "selected_server": "Server 1",
        "sla_status": status,
    }


old_successes = [make_experience("SLA_MET") for _ in range(40)]
recent_violations = [make_experience("SLA_VIOLATED") for _ in range(10)]

agent = DecisionRoutingAgent()
agent.set_memory(FakeMemory(old_successes + recent_violations))

score = agent.memory_score("Server 1", "MEDIUM_LOGIC", "NORMAL")
print("Historical SLA score:", round(score, 4))

assert score < 0.8, "Recent violations did not reduce the score enough!"
print("PASS: Recent SLA violations reduced the historical score.")
