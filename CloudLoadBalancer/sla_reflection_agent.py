class SLAReflectionAgent:

    def __init__(self, sla_latency_limit_ms=500):

        # SLA target
        self.sla_latency_limit_ms = sla_latency_limit_ms

        # Overall statistics
        self.total_requests = 0
        self.sla_met_count = 0
        self.sla_violated_count = 0
        self.failed_count = 0
        self.total_latency_ms = 0.0

        # Per-server statistics
        self.server_statistics = {}


    # ========================================================
    # INITIALIZE SERVER
    # ========================================================

    def _initialize_server(self, server_name):

        if server_name not in self.server_statistics:

            self.server_statistics[server_name] = {
                "total_requests": 0,
                "sla_met": 0,
                "sla_violated": 0,
                "failed": 0,
                "total_latency_ms": 0.0
            }


    # ========================================================
    # EVALUATE SLA
    # ========================================================

    def evaluate(self, actual_latency_ms, server_name=None, failed=False):

        actual_latency_ms = float(actual_latency_ms)

        # A failed request (timeout, connection error, 5xx) is always
        # an SLA violation, however fast the failure was.
        if failed:

            status = "SLA_VIOLATED"

            self.sla_violated_count += 1

            self.failed_count += 1

        # Check SLA
        elif actual_latency_ms <= self.sla_latency_limit_ms:

            status = "SLA_MET"

            self.sla_met_count += 1

        else:

            status = "SLA_VIOLATED"

            self.sla_violated_count += 1


        # Update overall statistics
        self.total_requests += 1

        self.total_latency_ms += actual_latency_ms


        # Update server statistics
        if server_name is not None:

            self._initialize_server(server_name)

            server_data = self.server_statistics[server_name]

            server_data["total_requests"] += 1

            server_data["total_latency_ms"] += actual_latency_ms

            if status == "SLA_MET":

                server_data["sla_met"] += 1

            else:

                server_data["sla_violated"] += 1

                if failed:

                    server_data["failed"] += 1


        return {
            "actual_latency_ms": round(
                actual_latency_ms,
                2
            ),

            "sla_limit_ms": self.sla_latency_limit_ms,

            "status": status,

            "failed": failed
        }


    # ========================================================
    # OVERALL SLA STATISTICS
    # ========================================================

    def get_statistics(self):

        if self.total_requests == 0:

            compliance_percentage = 0.0

            average_latency = 0.0

        else:

            compliance_percentage = (
                self.sla_met_count
                / self.total_requests
            ) * 100

            average_latency = (
                self.total_latency_ms
                / self.total_requests
            )


        return {

            "sla_limit_ms":
                self.sla_latency_limit_ms,

            "total_requests":
                self.total_requests,

            "sla_met":
                self.sla_met_count,

            "sla_violated":
                self.sla_violated_count,

            "failed_requests":
                self.failed_count,

            "compliance_percentage":
                round(
                    compliance_percentage,
                    2
                ),

            "average_latency_ms":
                round(
                    average_latency,
                    2
                )
        }


    # ========================================================
    # SERVER SLA STATISTICS
    # ========================================================

    def get_server_statistics(self):

        result = {}


        for server_name, data in self.server_statistics.items():

            total_requests = data["total_requests"]


            if total_requests == 0:

                compliance_percentage = 0.0

                average_latency = 0.0

            else:

                compliance_percentage = (
                    data["sla_met"]
                    / total_requests
                ) * 100

                average_latency = (
                    data["total_latency_ms"]
                    / total_requests
                )


            result[server_name] = {

                "total_requests":
                    total_requests,

                "sla_met":
                    data["sla_met"],

                "sla_violated":
                    data["sla_violated"],

                "failed":
                    data.get("failed", 0),

                "compliance_percentage":
                    round(
                        compliance_percentage,
                        2
                    ),

                "average_latency_ms":
                    round(
                        average_latency,
                        2
                    )
            }


        return result


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    sla_agent = SLAReflectionAgent()


    # --------------------------------------------------------
    # Test requests
    # --------------------------------------------------------

    print("Request 1:")

    print(
        sla_agent.evaluate(
            200,
            "Server 1"
        )
    )


    print("\nRequest 2:")

    print(
        sla_agent.evaluate(
            800,
            "Server 1"
        )
    )


    print("\nRequest 3:")

    print(
        sla_agent.evaluate(
            300,
            "Server 2"
        )
    )


    print("\nRequest 4:")

    print(
        sla_agent.evaluate(
            700,
            "Server 2"
        )
    )


    # --------------------------------------------------------
    # Overall statistics
    # --------------------------------------------------------

    print("\nOverall SLA Statistics:")

    print(
        sla_agent.get_statistics()
    )


    # --------------------------------------------------------
    # Per-server statistics
    # --------------------------------------------------------

    print("\nPer-Server SLA Statistics:")

    for server, statistics in (
        sla_agent.get_server_statistics().items()
    ):

        print(
            server,
            "->",
            statistics
        )