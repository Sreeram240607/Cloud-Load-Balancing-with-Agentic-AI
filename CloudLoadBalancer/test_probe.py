"""Offline test for the probe fix. Run: python test_probe.py"""
from collections import defaultdict, deque
from decision_routing_agent import DecisionRoutingAgent


class FakeMemory:
    def __init__(self):
        self.hist = defaultdict(lambda: deque(maxlen=50))
        self.counts = defaultdict(int)

    def add(self, server, ok):
        key = (server,)
        self.hist[key].append({"selected_server": server,
                               "sla_status": "SLA_MET" if ok else "SLA_VIOLATED"})
        self.counts[key] += 1

    def get_server_condition_experiences(self, server, w, t):
        return list(self.hist[(server,)])

    def get_server_condition_experience_count(self, server, w, t):
        return self.counts[(server,)]


def metrics():
    return [{"server": n, "cpu_percent": 20, "memory_percent": 30,
             "active_connections": 2, "latency_ms": 100, "health": 1,
             "restart_count": 0} for n in ("Server 1", "Server 2", "Server 3")]


def run(agent, memory, server3_ok, requests, tick):
    share = defaultdict(int)
    probes = 0
    for _ in range(requests):
        agent.now += tick
        d = agent.select_server("MEDIUM_LOGIC", "NORMAL", metrics())
        s = d["selected_server"]
        share[s] += 1
        probes += 1 if d["probe"] else 0
        memory.add(s, ok=(s != "Server 3" or server3_ok))
    return dict(share), probes


agent = DecisionRoutingAgent()
memory = FakeMemory()
agent.set_memory(memory)
agent.now = 0.0
agent._clock = lambda: agent.now

# Warm-up: all three healthy (like your 'All servers healthy' scenario)
for _ in range(30):
    for n in ("Server 1", "Server 2", "Server 3"):
        memory.add(n, ok=True)

# Phase 1: Server 3 slow for 300 requests (0.1 s apart)
share, probes = run(agent, memory, False, 300, 0.1)
print("Phase 1 (Server 3 slow):    ", share, "probes:", probes)
last100, _ = run(agent, memory, False, 100, 0.1)
print("  last 100 requests:        ", last100)
assert last100.get("Server 3", 0) <= 10, "Server 3 should be mostly avoided"

# Phase 2: Server 3 recovered
share, probes = run(agent, memory, True, 3000, 0.1)
print("Phase 2 (Server 3 recovered):", share, "probes:", probes)
last100, _ = run(agent, memory, True, 100, 0.1)
print("  last 100 requests:        ", last100)
assert last100.get("Server 3", 0) >= 20, "Server 3 should get traffic again"

# Probing disabled reproduces the old weakness
agent2 = DecisionRoutingAgent(); m2 = FakeMemory(); agent2.set_memory(m2)
agent2.now = 0.0; agent2._clock = lambda: agent2.now
agent2.probe_interval_seconds = 0
for _ in range(30):
    for n in ("Server 1", "Server 2", "Server 3"):
        m2.add(n, ok=True)
run(agent2, m2, False, 300, 0.1)
last, _ = run(agent2, m2, True, 3000, 0.1)
print("Without probing, after recovery:", last)
assert last.get("Server 3", 0) == 0, "old behaviour: never recovers"
print("TEST PASSED")
