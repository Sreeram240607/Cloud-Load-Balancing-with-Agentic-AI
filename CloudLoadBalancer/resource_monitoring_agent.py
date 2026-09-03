import docker
import time


class ResourceMonitoringAgent:

    def __init__(self):

        # Connect to Docker
        self.client = docker.from_env()

        # Map logical servers to Docker images
        self.servers = {
            "Server 1": "server1-image",
            "Server 2": "server2-image",
            "Server 3": "server3-image"
        }

        # These two values will later be updated
        # by the load balancer.
        self.application_metrics = {

            "Server 1": {
                "active_connections": 0,
                "latency_ms": 0
            },

            "Server 2": {
                "active_connections": 0,
                "latency_ms": 0
            },

            "Server 3": {
                "active_connections": 0,
                "latency_ms": 0
            }
        }

    # =========================================================
    # FIND CONTAINER
    # =========================================================

    def get_container(self, image_name):

        containers = self.client.containers.list()

        for container in containers:

            image_tags = container.image.tags

            for tag in image_tags:

                if image_name in tag:

                    return container

        return None

    # =========================================================
    # CPU UTILIZATION
    # =========================================================

    def calculate_cpu_percent(self, stats):

        cpu_stats = stats.get(
            "cpu_stats",
            {}
        )

        previous_cpu_stats = stats.get(
            "precpu_stats",
            {}
        )

        cpu_usage = cpu_stats.get(
            "cpu_usage",
            {}
        )

        previous_cpu_usage = previous_cpu_stats.get(
            "cpu_usage",
            {}
        )

        total_cpu = cpu_usage.get(
            "total_usage",
            0
        )

        previous_total_cpu = previous_cpu_usage.get(
            "total_usage",
            0
        )

        cpu_delta = (
            total_cpu -
            previous_total_cpu
        )

        system_cpu = cpu_stats.get(
            "system_cpu_usage",
            0
        )

        previous_system_cpu = previous_cpu_stats.get(
            "system_cpu_usage",
            0
        )

        system_delta = (
            system_cpu -
            previous_system_cpu
        )

        cpu_count = cpu_stats.get(
            "online_cpus",
            1
        )

        if system_delta > 0 and cpu_delta > 0:

            cpu_percent = (
                (cpu_delta / system_delta)
                * cpu_count
                * 100
            )

            return round(
                cpu_percent,
                2
            )

        return 0.0

    # =========================================================
    # MEMORY UTILIZATION
    # =========================================================

    def get_memory_metrics(self, stats):

        memory_stats = stats.get(
            "memory_stats",
            {}
        )

        memory_usage = memory_stats.get(
            "usage",
            0
        )

        memory_limit = memory_stats.get(
            "limit",
            1
        )

        memory_percent = (
            memory_usage /
            memory_limit
        ) * 100

        memory_usage_mb = (
            memory_usage /
            (1024 * 1024)
        )

        return (
            round(memory_percent, 2),
            round(memory_usage_mb, 2)
        )

    # =========================================================
    # NETWORK I/O
    # =========================================================

    def get_network_metrics(self, stats):

        networks = stats.get(
            "networks",
            {}
        )

        total_rx = 0
        total_tx = 0

        for network in networks.values():

            total_rx += network.get(
                "rx_bytes",
                0
            )

            total_tx += network.get(
                "tx_bytes",
                0
            )

        rx_mb = (
            total_rx /
            (1024 * 1024)
        )

        tx_mb = (
            total_tx /
            (1024 * 1024)
        )

        return (
            round(rx_mb, 2),
            round(tx_mb, 2)
        )

    # =========================================================
    # SERVER METRICS
    # =========================================================

    def get_server_metrics(
        self,
        server_name,
        image_name
    ):

        container = self.get_container(
            image_name
        )

        # -----------------------------------------------------
        # Container not found
        # -----------------------------------------------------

        if container is None:

            return {

                "server":
                    server_name,

                "container_id":
                    None,

                "status":
                    "NOT_FOUND",

                "health":
                    0,

                "cpu_percent":
                    0,

                "memory_percent":
                    0,

                "memory_usage_mb":
                    0,

                "active_connections":
                    0,

                "latency_ms":
                    0,

                "network_rx_mb":
                    0,

                "network_tx_mb":
                    0,

                "restart_count":
                    0
            }

        # -----------------------------------------------------
        # Container status
        # -----------------------------------------------------

        status = container.status

        if status == "running":

            health = 1

        else:

            health = 0

        # -----------------------------------------------------
        # Docker statistics
        # -----------------------------------------------------

        stats = container.stats(
            stream=False
        )

        # -----------------------------------------------------
        # CPU
        # -----------------------------------------------------

        cpu_percent = (
            self.calculate_cpu_percent(
                stats
            )
        )

        # -----------------------------------------------------
        # MEMORY
        # -----------------------------------------------------

        (
            memory_percent,
            memory_usage_mb
        ) = self.get_memory_metrics(
            stats
        )

        # -----------------------------------------------------
        # NETWORK
        # -----------------------------------------------------

        (
            network_rx_mb,
            network_tx_mb
        ) = self.get_network_metrics(
            stats
        )

        # -----------------------------------------------------
        # RESTART COUNT
        # -----------------------------------------------------

        restart_count = container.attrs.get(
            "RestartCount",
            0
        )

        # -----------------------------------------------------
        # APPLICATION METRICS
        # -----------------------------------------------------

        active_connections = (
            self.application_metrics[
                server_name
            ]["active_connections"]
        )

        latency_ms = (
            self.application_metrics[
                server_name
            ]["latency_ms"]
        )

        # -----------------------------------------------------
        # FINAL RESULT
        # -----------------------------------------------------

        return {

            "server":
                server_name,

            "container_id":
                container.short_id,

            "status":
                status,

            "health":
                health,

            "cpu_percent":
                cpu_percent,

            "memory_percent":
                memory_percent,

            "memory_usage_mb":
                memory_usage_mb,

            "active_connections":
                active_connections,

            "latency_ms":
                latency_ms,

            "network_rx_mb":
                network_rx_mb,

            "network_tx_mb":
                network_tx_mb,

            "restart_count":
                restart_count
        }

    # =========================================================
    # GET ALL SERVERS
    # =========================================================

    def get_all_metrics(self):

        results = {}

        for (
            server_name,
            image_name
        ) in self.servers.items():

            results[server_name] = (
                self.get_server_metrics(
                    server_name,
                    image_name
                )
            )

        return results

    # =========================================================
    # UPDATE APPLICATION METRICS
    # =========================================================

    def update_application_metrics(
        self,
        server_name,
        active_connections,
        latency_ms
    ):

        if server_name in self.application_metrics:

            self.application_metrics[
                server_name
            ]["active_connections"] = (
                active_connections
            )

            self.application_metrics[
                server_name
            ]["latency_ms"] = (
                latency_ms
            )


# =============================================================
# TESTING
# =============================================================

if __name__ == "__main__":

    agent = ResourceMonitoringAgent()

    print(
        "\nResource Monitoring Agent Started\n"
    )

    while True:

        metrics = agent.get_all_metrics()

        for server, data in metrics.items():

            print(
                f"{server} | "
                f"Status: {data['status']} | "
                f"Health: {data['health']} | "
                f"CPU: {data['cpu_percent']}% | "
                f"Memory: {data['memory_percent']}% | "
                f"Memory Usage: "
                f"{data['memory_usage_mb']} MB | "
                f"Active: "
                f"{data['active_connections']} | "
                f"Latency: "
                f"{data['latency_ms']} ms | "
                f"RX: "
                f"{data['network_rx_mb']} MB | "
                f"TX: "
                f"{data['network_tx_mb']} MB | "
                f"Restarts: "
                f"{data['restart_count']}"
            )

        print("-" * 120)

        time.sleep(2)