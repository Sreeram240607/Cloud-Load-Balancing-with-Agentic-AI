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


def experience(server, status):
    return {
        "workload_type": "MEDIUM_LOGIC",
        "traffic_state": "NORMAL",
        "selected_server": server,
        "sla_status": status,
    }


def make_servers(server_names=("Server 1", "Server 2", "Server 3")):
    return [
        {
            "server": name,
            "cpu_percent": 40,
            "memory_percent": 40,
            "active_connections": 10,
            "latency_ms": 300,
            "health": 1,
            "restart_count": 0,
        }
        for name in server_names
    ]


def run_learning_and_fairness_test():
    history = (
        [experience("Server 1", "SLA_MET") for _ in range(40)]
        + [experience("Server 1", "SLA_VIOLATED") for _ in range(10)]
        + [experience("Server 2", "SLA_MET") for _ in range(50)]
        + [experience("Server 3", "SLA_MET") for _ in range(50)]
    )

    agent = DecisionRoutingAgent()
    agent.set_memory(FakeMemory(history))
    agent.fairness_tolerance = 0.08

    servers = make_servers()

    historical_scores = {}
    final_scores = {}

    print("\nHistorical SLA and final scores:\n")
    for server in servers:
        result = agent.calculate_server_score(
            server, "MEDIUM_LOGIC", "NORMAL"
        )
        name = result["server"]
        historical_scores[name] = result["historical_memory_score"]
        final_scores[name] = result["score"]
        print(
            f'{name}: Historical={historical_scores[name]:.4f}, '
            f'Final={final_scores[name]:.4f}'
        )

    assert historical_scores["Server 1"] < historical_scores["Server 2"]
    assert historical_scores["Server 1"] < historical_scores["Server 3"]
    assert final_scores["Server 1"] < final_scores["Server 2"]
    assert final_scores["Server 1"] < final_scores["Server 3"]

    selections = []
    print("\nRouting decisions:\n")
    for number in range(1, 7):
        result = agent.select_server(
            workload_type="MEDIUM_LOGIC",
            traffic_state="NORMAL",
            resource_metrics=servers,
        )
        selected = result["selected_server"]
        selections.append(selected)
        print(f"Request {number}: {selected}")

    print("\nSelection summary:")
    for name in ["Server 1", "Server 2", "Server 3"]:
        print(f"{name}: {selections.count(name)} selections")

    assert len(selections) == 6
    assert "Server 1" not in selections, (
        "A server with substantially worse established SLA history "
        "should be filtered from the eligible routing pool."
    )
    assert selections.count("Server 2") == 3
    assert selections.count("Server 3") == 3

    print("\nPASS: SLA history affects server scores.")
    print("PASS: Poor-SLA server is excluded from eligible candidates.")
    print("PASS: Fairness distributes requests equally among remaining servers.")


def run_new_server_and_unhealthy_tests():
    # New servers without history should not be excluded just for having
    # no observations.
    agent = DecisionRoutingAgent()
    agent.set_memory(FakeMemory([]))
    servers = make_servers(("New Server A", "New Server B"))
    result = agent.select_server("MEDIUM_LOGIC", "NORMAL", servers)
    assert result["selected_server"] in ("New Server A", "New Server B")

    # Unhealthy servers must never be selected.
    agent = DecisionRoutingAgent()
    agent.set_memory(FakeMemory([]))
    servers = make_servers(("Healthy Server", "Unhealthy Server"))
    servers[1]["health"] = 0
    result = agent.select_server("MEDIUM_LOGIC", "NORMAL", servers)
    assert result["selected_server"] == "Healthy Server"

    # If all servers are unhealthy, return no selected server.
    for server in servers:
        server["health"] = 0
    result = agent.select_server("MEDIUM_LOGIC", "NORMAL", servers)
    assert result["selected_server"] is None
    assert result["decision"] == "NO_HEALTHY_SERVER"

    print("PASS: New servers without history remain eligible.")
    print("PASS: Unhealthy servers are not selected.")


if __name__ == "__main__":
    run_learning_and_fairness_test()
    run_new_server_and_unhealthy_tests()
