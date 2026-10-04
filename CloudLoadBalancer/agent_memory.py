class AgentMemory:

    def __init__(self):

        self.experiences = []


    # ========================================================
    # STORE EXPERIENCE
    # ========================================================

    def store_experience(
        self,
        workload_type,
        traffic_state,
        selected_server,
        actual_latency_ms,
        sla_limit_ms,
        sla_status
    ):

        experience = {

            "workload_type":
                workload_type,

            "traffic_state":
                traffic_state,

            "selected_server":
                selected_server,

            "actual_latency_ms":
                round(
                    float(actual_latency_ms),
                    2
                ),

            "sla_limit_ms":
                sla_limit_ms,

            "sla_status":
                sla_status
        }


        self.experiences.append(
            experience
        )


    # ========================================================
    # GET ALL EXPERIENCES
    # ========================================================

    def get_all_experiences(self):

        return self.experiences


    # ========================================================
    # GET EXPERIENCES FOR A SERVER
    # ========================================================

    def get_server_experiences(
        self,
        server_name
    ):

        return [

            experience

            for experience in self.experiences

            if experience["selected_server"]
            == server_name
        ]


        # ========================================================
    # GET EXPERIENCES FOR WORKLOAD AND TRAFFIC CONDITION
    # ========================================================

    def get_condition_experiences(
        self,
        workload_type,
        traffic_state
    ):

        return [
            experience
            for experience in self.experiences
            if experience["workload_type"] == workload_type
            and experience["traffic_state"] == traffic_state
        ]


    # ========================================================
    # GET SERVER STATISTICS
    # ========================================================

    def get_server_statistics(
        self,
        server_name
    ):

        experiences = (
            self.get_server_experiences(
                server_name
            )
        )


        total_requests = len(
            experiences
        )


        if total_requests == 0:

            return {

                "server":
                    server_name,

                "total_requests":
                    0,

                "sla_met":
                    0,

                "sla_violated":
                    0,

                "compliance_percentage":
                    0.0,

                "average_latency_ms":
                    0.0
            }


        sla_met = sum(

            1

            for experience in experiences

            if experience["sla_status"]
            == "SLA_MET"
        )


        sla_violated = sum(

            1

            for experience in experiences

            if experience["sla_status"]
            == "SLA_VIOLATED"
        )


        total_latency = sum(

            experience[
                "actual_latency_ms"
            ]

            for experience in experiences
        )


        compliance_percentage = (

            sla_met
            / total_requests

        ) * 100


        average_latency = (

            total_latency
            / total_requests
        )


        return {

            "server":
                server_name,

            "total_requests":
                total_requests,

            "sla_met":
                sla_met,

            "sla_violated":
                sla_violated,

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
    # GET ALL SERVER STATISTICS
    # ========================================================

    def get_all_server_statistics(
        self
    ):

        servers = [

            "Server 1",
            "Server 2",
            "Server 3"
        ]


        statistics = {}


        for server in servers:

            statistics[server] = (
                self.get_server_statistics(
                    server
                )
            )


        return statistics


    # ========================================================
    # MEMORY SIZE
    # ========================================================

    def get_memory_size(self):

        return len(
            self.experiences
        )


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    memory = AgentMemory()


    # --------------------------------------------------------
    # Store sample experiences
    # --------------------------------------------------------

    memory.store_experience(

        workload_type="HEAVY_COMPUTE",

        traffic_state="HIGH_VOLUME",

        selected_server="Server 1",

        actual_latency_ms=620,

        sla_limit_ms=500,

        sla_status="SLA_VIOLATED"
    )


    memory.store_experience(

        workload_type="LIGHT_COMPUTE",

        traffic_state="NORMAL",

        selected_server="Server 1",

        actual_latency_ms=300,

        sla_limit_ms=500,

        sla_status="SLA_MET"
    )


    memory.store_experience(

        workload_type="MEDIUM_LOGIC",

        traffic_state="NORMAL",

        selected_server="Server 2",

        actual_latency_ms=400,

        sla_limit_ms=500,

        sla_status="SLA_MET"
    )


    memory.store_experience(

        workload_type="HEAVY_COMPUTE",

        traffic_state="HIGH_VOLUME",

        selected_server="Server 2",

        actual_latency_ms=700,

        sla_limit_ms=500,

        sla_status="SLA_VIOLATED"
    )


    # --------------------------------------------------------
    # Display experiences
    # --------------------------------------------------------

    print("Stored Experiences:")

    for experience in (
        memory.get_all_experiences()
    ):

        print(experience)


    # --------------------------------------------------------
    # Memory size
    # --------------------------------------------------------

    print(
        "\nTotal Experiences:",
        memory.get_memory_size()
    )


    # --------------------------------------------------------
    # Server statistics
    # --------------------------------------------------------

    print(
        "\nServer Statistics:"
    )


    all_statistics = (
        memory.get_all_server_statistics()
    )


    for server, statistics in (
        all_statistics.items()
    ):

        print(
            server,
            "->",
            statistics
        )