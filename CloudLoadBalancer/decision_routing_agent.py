class DecisionRoutingAgent:
    """
    Decision / Routing Agent

    Selects the most suitable backend server using:

    1. Workload Type
    2. Traffic State
    3. CPU Utilization
    4. Memory Utilization
    5. Active Connections
    6. Processing Latency
    7. Health Status
    8. Restart Count

    This is a score-based decision engine with recency-weighted SLA learning.
    Historical SLA performance can restrict fairness eligibility when a server
    has enough observations and performs substantially worse than its peers.
    """

    def __init__(self):

        # Agent Memory reference
        self.memory = None

        # =====================================================
        # FAIRNESS SETTINGS & ROUTING COUNTERS
        # =====================================================
        # Track how often this agent selects each server.
        # These counters are in-memory and reset when the agent restarts.
        self.routing_counts = {}
        self._routing_lock = __import__("threading").Lock()

        # Fairness applies only when scores are almost identical. This prevents
        # balancing counts from routinely overriding a meaningfully better score.
        self.fairness_tolerance = 0.02

        # SLA-history eligibility settings. These apply only when a server
        # has enough history; new/unknown servers are not penalized for
        # lacking observations. A server is filtered when its historical
        # score is more than this gap below the best experienced server.
        self.sla_history_min_samples = 5
        self.sla_history_gap = 0.15

        # =====================================================
        # BASE RESOURCE WEIGHTS
        # =====================================================

        self.cpu_weight = 0.25

        self.memory_weight = 0.15

        self.connection_weight = 0.20

        self.latency_weight = 0.25

        self.health_weight = 0.10

        self.restart_weight = 0.05

    # =========================================================
    # NORMALIZE CPU / MEMORY
    # =========================================================

    # =========================================================
    # CONNECT AGENT MEMORY
    # =========================================================

    def set_memory(self, memory):

        self.memory = memory

    def resource_score(self, utilization):

        """
        Converts utilization into a suitability score.

        Lower utilization = better score.

        Example:

        CPU = 20%  -> 0.80
        CPU = 50%  -> 0.50
        CPU = 90%  -> 0.10
        """

        utilization = max(
            0,
            min(utilization, 100)
        )

        return 1 - (utilization / 100)

    # =========================================================
    # CONNECTION SCORE
    # =========================================================

    def connection_score(self, active_connections):

        """
        Lower number of active requests/connections
        means more available capacity.

        We use 100 as the saturation reference point
        for the first prototype.
        """

        active_connections = max(
            0,
            active_connections
        )

        return max(
            0,
            1 - (active_connections / 100)
        )

    # =========================================================
    # LATENCY SCORE
    # =========================================================

    def latency_score(self, latency_ms):

        """
        Converts response latency into a suitability score.

        Lower latency = better score.

        0 ms       -> 1.0
        100 ms     -> 0.90
        500 ms     -> 0.50
        1000+ ms   -> 0.0
        """

        latency_ms = max(
            0,
            latency_ms
        )

        return max(
            0,
            1 - (latency_ms / 1000)
        )

    # =========================================================
    # RESTART SCORE
    # =========================================================

    def restart_score(self, restart_count):

        """
        Servers with fewer restarts receive a higher score.
        """

        restart_count = max(
            0,
            restart_count
        )

        return 1 / (1 + restart_count)

    # =========================================================
    # WORKLOAD ADJUSTMENT
    # =========================================================

    def workload_adjustment(
        self,
        workload_type,
        cpu_score,
        memory_score,
        connection_score,
        latency_score
    ):

        """
        Different workloads emphasize different
        resource characteristics.

        HEAVY_COMPUTE:
            CPU and memory become more important.

        MEDIUM_LOGIC:
            Balanced resource requirements.

        LIGHT_COMPUTE:
            Latency and availability become more important.
        """

        # -----------------------------------------------------
        # HEAVY WORKLOAD
        # -----------------------------------------------------

        if workload_type == "HEAVY_COMPUTE":

            return (

                cpu_score * 0.40 +

                memory_score * 0.20 +

                connection_score * 0.20 +

                latency_score * 0.20
            )

        # -----------------------------------------------------
        # MEDIUM WORKLOAD
        # -----------------------------------------------------

        elif workload_type == "MEDIUM_LOGIC":

            return (

                cpu_score * 0.30 +

                memory_score * 0.20 +

                connection_score * 0.25 +

                latency_score * 0.25
            )

        # -----------------------------------------------------
        # LIGHT WORKLOAD
        # -----------------------------------------------------

        elif workload_type == "LIGHT_COMPUTE":

            return (

                cpu_score * 0.20 +

                memory_score * 0.15 +

                connection_score * 0.30 +

                latency_score * 0.35
            )

        # -----------------------------------------------------
        # UNKNOWN WORKLOAD
        # -----------------------------------------------------

        else:

            return (

                cpu_score * 0.25 +

                memory_score * 0.20 +

                connection_score * 0.30 +

                latency_score * 0.25
            )

    # =========================================================
    # TRAFFIC STATE ADJUSTMENT
    # =========================================================

    def traffic_adjustment(
        self,
        traffic_state,
        connection_score,
        latency_score
    ):

        """
        Adjusts routing preference according to
        the overall traffic condition.
        """

        # -----------------------------------------------------
        # NORMAL TRAFFIC
        # -----------------------------------------------------

        if traffic_state == "NORMAL":

            return (

                connection_score * 0.40 +

                latency_score * 0.60
            )

        # -----------------------------------------------------
        # HIGH VOLUME
        # -----------------------------------------------------

        elif traffic_state == "HIGH_VOLUME":

            return (

                connection_score * 0.60 +

                latency_score * 0.40
            )

        # -----------------------------------------------------
        # BURST TRAFFIC
        # -----------------------------------------------------

        elif traffic_state == "BURST":

            return (

                connection_score * 0.70 +

                latency_score * 0.30
            )

        # -----------------------------------------------------
        # UNKNOWN TRAFFIC STATE
        # -----------------------------------------------------

        else:

            return (

                connection_score * 0.50 +

                latency_score * 0.50
            )

    # =========================================================
    # MEMORY SCORE
    # =========================================================

    
    def memory_score(
        self,
        server_name,
        workload_type,
        traffic_state
    ):
        """Score the latest bounded history for this server and condition."""
        if self.memory is None:
            return 0.5

        # AgentMemory's indexed method avoids scanning the full history.
        if hasattr(self.memory, "get_server_condition_experiences"):
            server_experiences = self.memory.get_server_condition_experiences(
                server_name, workload_type, traffic_state
            )
        else:
            # Backward compatibility with older AgentMemory implementations.
            experiences = self.memory.get_condition_experiences(
                workload_type, traffic_state
            )
            server_experiences = [
                experience for experience in experiences
                if experience.get("selected_server") == server_name
            ][-50:]

        if not server_experiences:
            return 0.5

        half_life = 15.0
        weighted_successes = 0.0
        total_weight = 0.0
        count = len(server_experiences)

        for index, experience in enumerate(server_experiences):
            age = count - 1 - index
            weight = 0.5 ** (age / half_life)
            total_weight += weight
            if experience.get("sla_status") == "SLA_MET":
                weighted_successes += weight

        return (weighted_successes + 1.0) / (total_weight + 2.0)

    def history_observation_count(self, server_name, workload_type, traffic_state):
        """Count all observations using an index, not a full history scan."""
        if self.memory is None:
            return 0

        if hasattr(self.memory, "get_server_condition_experience_count"):
            return self.memory.get_server_condition_experience_count(
                server_name, workload_type, traffic_state
            )

        experiences = self.memory.get_condition_experiences(
            workload_type, traffic_state
        )
        return sum(
            1 for experience in experiences
            if experience.get("selected_server") == server_name
        )

    # =========================================================
    # CALCULATE SERVER SCORE
    # =========================================================

    def calculate_server_score(
        self,
        server,
        workload_type,
        traffic_state
    ):

        """
        Calculate suitability score for one server.
        """

        cpu = server.get(
            "cpu_percent",
            100
        )

        memory = server.get(
            "memory_percent",
            100
        )

        active_connections = server.get(
            "active_connections",
            100
        )

        latency = server.get(
            "latency_ms",
            1000
        )

        health = server.get(
            "health",
            0
        )

        restart_count = server.get(
            "restart_count",
            0
        )

        # -----------------------------------------------------
        # HEALTH CHECK
        # -----------------------------------------------------

        if health != 1:

            return {

                "server": server["server"],

                "score": 0.0,

                "status": "UNHEALTHY",

                "reason": "Server is not healthy"
            }

        # -----------------------------------------------------
        # INDIVIDUAL SCORES
        # -----------------------------------------------------

        cpu_score = self.resource_score(
            cpu
        )

        memory_score = self.resource_score(
            memory
        )

        connection_score = self.connection_score(
            active_connections
        )

        latency_score = self.latency_score(
            latency
        )

        health_score = 1.0

        restart_score = self.restart_score(
            restart_count
        )

        # -----------------------------------------------------
        # BASE RESOURCE SCORE
        # -----------------------------------------------------

        base_score = (

            cpu_score *
            self.cpu_weight

            +

            memory_score *
            self.memory_weight

            +

            connection_score *
            self.connection_weight

            +

            latency_score *
            self.latency_weight

            +

            health_score *
            self.health_weight

            +

            restart_score *
            self.restart_weight
        )

        # -----------------------------------------------------
        # WORKLOAD SCORE
        # -----------------------------------------------------

        workload_score = self.workload_adjustment(

            workload_type,

            cpu_score,

            memory_score,

            connection_score,

            latency_score
        )

        # -----------------------------------------------------
        # TRAFFIC SCORE
        # -----------------------------------------------------

        traffic_score = self.traffic_adjustment(

            traffic_state,

            connection_score,

            latency_score
        )

        # -----------------------------------------------------
        # MEMORY SCORE
        # -----------------------------------------------------

        historical_memory_score = self.memory_score(

            server["server"],

            workload_type,

            traffic_state
        )
        # -----------------------------------------------------
        # FINAL SCORE
        # -----------------------------------------------------

        final_score = (

            base_score * 0.45

            +

            workload_score * 0.25

            +

            traffic_score * 0.15

            +

            historical_memory_score * 0.15
        )

        return {

            "server": server["server"],

            "score": round(
                final_score,
                4
            ),

            "status": "HEALTHY",

            "cpu_score": round(
                cpu_score,
                4
            ),

            "memory_score": round(
                memory_score,
                4
            ),

            "connection_score": round(
                connection_score,
                4
            ),

            "latency_score": round(
                latency_score,
                4
            ),

            "workload_score": round(
                workload_score,
                4
            ),

            "traffic_score": round(
                traffic_score,
                4
            ),

            "historical_memory_score": round(
                historical_memory_score,
                4
            ),

            "restart_score": round(
                restart_score,
                4
            )
        }

    # =========================================================
    # SELECT BEST SERVER
    # =========================================================

    def select_server(
        self,
        workload_type,
        traffic_state,
        resource_metrics
    ):

        """
        Select the server with the highest score.

        Parameters
        ----------
        workload_type:
            LIGHT_COMPUTE / MEDIUM_LOGIC / HEAVY_COMPUTE

        traffic_state:
            NORMAL / HIGH_VOLUME / BURST

        resource_metrics:
            Live resource information received from
            Resource Monitoring Agent.
        """

        server_scores = []

        # -----------------------------------------------------
        # Score every available server
        # -----------------------------------------------------

        for server in resource_metrics:

            result = self.calculate_server_score(

                server,

                workload_type,

                traffic_state
            )

            server_scores.append(
                result
            )

        # -----------------------------------------------------
        # Keep only healthy servers
        # -----------------------------------------------------

        healthy_servers = [

            result

            for result in server_scores

            if result["status"] == "HEALTHY"
        ]

        # -----------------------------------------------------
        # No healthy server
        # -----------------------------------------------------

        if not healthy_servers:

            return {

                "selected_server": None,

                "selected_score": 0.0,

                "workload_type":
                    workload_type,

                "traffic_state":
                    traffic_state,

                "server_scores":
                    server_scores,

                "decision":
                    "NO_HEALTHY_SERVER"
            }

        # -----------------------------------------------------
        # SLA-AWARE ELIGIBILITY, THEN FAIRNESS-AWARE SELECTION
        # -----------------------------------------------------

        # First apply the existing score-based fairness window.
        best_score = max(server["score"] for server in healthy_servers)

        eligible_servers = [
            server
            for server in healthy_servers
            if server["score"] >= best_score - self.fairness_tolerance
        ]

        # Next, compare historical SLA scores only for servers with enough
        # observations. New servers are retained because their history is
        # insufficient to justify excluding them.
        experienced_servers = [
            server for server in eligible_servers
            if self.history_observation_count(
                server["server"], workload_type, traffic_state
            ) >= self.sla_history_min_samples
        ]

        if experienced_servers:
            best_historical_score = max(
                server["historical_memory_score"]
                for server in experienced_servers
            )

            reliable_candidates = [
                server for server in eligible_servers
                if (
                    self.history_observation_count(
                        server["server"], workload_type, traffic_state
                    ) < self.sla_history_min_samples
                    or server["historical_memory_score"]
                    >= best_historical_score - self.sla_history_gap
                )
            ]

            # Keep a safe fallback: never produce an empty candidate list.
            if reliable_candidates:
                eligible_servers = reliable_candidates

        # Initialize counters and choose atomically because Flask may process
        # multiple fake-user requests concurrently.
        with self._routing_lock:
            for server in healthy_servers:
                self.routing_counts.setdefault(server["server"], 0)

            # Fairness is only a tie-breaker among near-equal scores. The score
            # remains the primary criterion; counts cannot select a much worse
            # candidate merely because it has been selected less often.
            best_server = min(
                eligible_servers,
                key=lambda server: (
                    self.routing_counts[server["server"]],
                    -server["score"],
                ),
            )
            selected_server = best_server["server"]
            self.routing_counts[selected_server] += 1

        # -----------------------------------------------------
        # RETURN DECISION
        # -----------------------------------------------------

        return {
            "selected_server": selected_server,
            "selected_score": best_server["score"],
            "workload_type": workload_type,
            "traffic_state": traffic_state,
            "server_scores": server_scores,
            "decision": "ROUTE_TO_SELECTED_SERVER"
        }


# =============================================================
# NO AUTOMATIC TEST DATA HERE
# =============================================================

if __name__ == "__main__":

    print(
        "Decision Routing Agent loaded successfully."
    )

    print(
        "Waiting for live data from "
        "Traffic Profiling Agent and "
        "Resource Monitoring Agent."
    )