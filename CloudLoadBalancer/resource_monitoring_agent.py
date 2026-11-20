from kubernetes import client, config
from kubernetes.client.rest import ApiException
import time
import threading
import copy


class ResourceMonitoringAgent:

    def __init__(self):

        # =========================================================
        # CONNECT TO KUBERNETES
        # =========================================================

        try:
            # Use in-cluster configuration when the agent runs
            # inside a Kubernetes Pod.
            #
            # Fall back to the local kubeconfig when running
            # directly from the Windows host for testing.
            try:
                config.load_incluster_config()
                print("Connected to Kubernetes cluster from inside Pod")
            except config.ConfigException:
                try:
                    config.load_kube_config()
                    print("Connected to Kubernetes cluster from local machine")
                except Exception:
                    print("Warning: Running without Kubernetes cluster connection.")

        except Exception as e:
            print(f"Failed to connect to Kubernetes: {e}")
            raise

        # Kubernetes APIs
        self.core_api = client.CoreV1Api()

        # Metrics API is accessed through the custom objects API
        self.custom_api = client.CustomObjectsApi()

        # =========================================================
        # MAP LOGICAL SERVERS TO KUBERNETES LABELS
        # =========================================================

        self.servers = {
            "Server 1": "server1",
            "Server 2": "server2",
            "Server 3": "server3"
        }

        # =========================================================
        # APPLICATION METRICS
        # =========================================================

        # These values are updated by the Load Balancer.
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

        # Kubernetes API data changes more slowly than request-level metrics.
        # Keep a short-lived cache and refresh it in the background after the
        # first snapshot so requests do not wait on six API calls every time.
        self.metrics_cache_ttl_seconds = max(0.5, float(
            __import__("os").environ.get("RESOURCE_METRICS_CACHE_TTL", "2.0")
        ))
        self._cache_lock = threading.RLock()
        self._metrics_cache = {}
        self._metrics_cache_updated_at = 0.0
        self._refresh_in_progress = False
        self._cache_ready = threading.Event()

    # =========================================================
    # FIND KUBERNETES POD
    # =========================================================

    def get_pod(self, app_label):

        try:

            pods = self.core_api.list_namespaced_pod(
                namespace="default",
                label_selector=f"app={app_label}"
            )

            # Find a running pod
            for pod in pods.items:

                if pod.status.phase == "Running":
                    return pod

            # If no Running pod exists, return first pod
            if pods.items:
                return pods.items[0]

            return None

        except ApiException as e:

            print(
                f"Kubernetes API error while finding "
                f"pod for {app_label}: {e}"
            )

            return None

    # =========================================================
    # GET POD METRICS
    # =========================================================

    def get_pod_metrics(self, pod_name):

        try:

            metrics = self.custom_api.get_namespaced_custom_object(
                group="metrics.k8s.io",
                version="v1beta1",
                namespace="default",
                plural="pods",
                name=pod_name
            )

            return metrics

        except ApiException as e:

            print(
                f"Metrics API error for pod "
                f"{pod_name}: {e}"
            )

            return None

    # =========================================================
    # CONVERT CPU VALUE TO MILLICORES
    # =========================================================

    def cpu_to_millicores(self, cpu):

        if cpu is None:
            return 0.0

        cpu = str(cpu)

        try:

            if cpu.endswith("n"):
                # nanocores
                return float(cpu[:-1]) / 1_000_000

            elif cpu.endswith("u"):
                # microcores
                return float(cpu[:-1]) / 1_000

            elif cpu.endswith("m"):
                # millicores
                return float(cpu[:-1])

            else:
                # cores
                return float(cpu) * 1000

        except ValueError:
            return 0.0

    # =========================================================
    # CONVERT MEMORY VALUE TO MB
    # =========================================================

    def memory_to_mb(self, memory):

        if memory is None:
            return 0.0

        memory = str(memory)

        try:

            if memory.endswith("Ki"):
                return float(memory[:-2]) / 1024

            elif memory.endswith("Mi"):
                return float(memory[:-2])

            elif memory.endswith("Gi"):
                return float(memory[:-2]) * 1024

            elif memory.endswith("Ti"):
                return float(memory[:-2]) * 1024 * 1024

            elif memory.endswith("K"):
                return float(memory[:-1]) / 1024

            elif memory.endswith("M"):
                return float(memory[:-1])

            elif memory.endswith("G"):
                return float(memory[:-1]) * 1024

            else:
                # Assume bytes
                return float(memory) / (1024 * 1024)

        except ValueError:
            return 0.0

    # =========================================================
    # GET CPU AND MEMORY
    # =========================================================

    def get_resource_usage(self, pod_name):

        metrics = self.get_pod_metrics(pod_name)

        if metrics is None:
            return 0.0, 0.0, 0.0

        try:

            containers = metrics.get(
                "containers",
                []
            )

            total_cpu_millicores = 0.0
            total_memory_mb = 0.0

            for container in containers:

                usage = container.get(
                    "usage",
                    {}
                )

                cpu = usage.get(
                    "cpu",
                    "0"
                )

                memory = usage.get(
                    "memory",
                    "0"
                )

                total_cpu_millicores += (
                    self.cpu_to_millicores(cpu)
                )

                total_memory_mb += (
                    self.memory_to_mb(memory)
                )

            # -------------------------------------------------
            # CPU PERCENT
            # -------------------------------------------------
            #
            # We use the same simple prototype assumption
            # that 1000 millicores = 100% of one CPU.
            #
            # This gives:
            #
            # 10m  -> 1%
            # 20m  -> 2%
            # 100m -> 10%
            #
            # This is a prototype representation, not a
            # universal Kubernetes CPU utilization percentage.
            # -------------------------------------------------

            cpu_percent = (
                total_cpu_millicores / 10
            )

            cpu_percent = max(
                0.0,
                min(100.0, cpu_percent)
            )

            return (
                round(cpu_percent, 2),
                round(total_memory_mb, 2),
                round(total_cpu_millicores, 2)
            )

        except Exception as e:

            print(
                f"Error processing metrics "
                f"for {pod_name}: {e}"
            )

            return 0.0, 0.0, 0.0

    # =========================================================
    # GET SERVER METRICS
    # =========================================================

    def get_server_metrics(
        self,
        server_name,
        app_label
    ):

        pod = self.get_pod(
            app_label
        )

        # -----------------------------------------------------
        # POD NOT FOUND
        # -----------------------------------------------------

        if pod is None:

            return {

                "server":
                    server_name,

                "pod_name":
                    None,

                "pod_ip":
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

                "restart_count":
                    0
            }

        # -----------------------------------------------------
        # POD STATUS
        # -----------------------------------------------------

        pod_status = pod.status.phase

        if pod_status == "Running":
            health = 1
        else:
            health = 0

        # -----------------------------------------------------
        # POD IP
        # -----------------------------------------------------

        pod_ip = pod.status.pod_ip

        # -----------------------------------------------------
        # RESTART COUNT
        # -----------------------------------------------------

        restart_count = 0

        if pod.status.container_statuses:

            for container_status in (
                pod.status.container_statuses
            ):

                restart_count += (
                    container_status.restart_count or 0
                )

        # -----------------------------------------------------
        # CPU + MEMORY
        # -----------------------------------------------------

        (
            cpu_percent,
            memory_usage_mb,
            cpu_millicores
        ) = self.get_resource_usage(
            pod.metadata.name
        )

        # -----------------------------------------------------
        # MEMORY PERCENT
        # -----------------------------------------------------
        #
        # Metrics Server gives current memory usage.
        # To keep compatibility with your old interface,
        # we calculate percentage against a configurable
        # prototype reference of 512 MB.
        #
        # This value is a project design/reference value,
        # not Kubernetes' actual memory utilization percentage.
        # -----------------------------------------------------

        memory_reference_mb = 512.0

        memory_percent = (
            memory_usage_mb /
            memory_reference_mb
        ) * 100

        memory_percent = max(
            0.0,
            min(100.0, memory_percent)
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
        # NETWORK METRICS
        # -----------------------------------------------------
        #
        # Metrics Server does not provide per-pod network
        # byte counters through the same API.
        #
        # Keep these fields for compatibility.
        # They can be implemented later if required.
        # -----------------------------------------------------

        # network_rx_mb = 0.0
        # network_tx_mb = 0.0

        # -----------------------------------------------------
        # FINAL RESULT
        # -----------------------------------------------------

        return {

            "server":
                server_name,

            "pod_name":
                pod.metadata.name,

            "pod_ip":
                pod_ip,

            "status":
                pod_status,

            "health":
                health,

            "cpu_percent":
                cpu_percent,

            "memory_percent":
                round(memory_percent, 2),

            "memory_usage_mb":
                round(memory_usage_mb, 2),

            "active_connections":
                active_connections,

            "latency_ms":
                latency_ms,

            "restart_count":
                restart_count
        }

    # =========================================================
    # GET ALL SERVERS
    # =========================================================

    def _refresh_kubernetes_metrics(self):
        """Fetch slow-changing Kubernetes metrics once and cache them."""
        try:
            snapshot = {}
            for server_name, app_label in self.servers.items():
                data = self.get_server_metrics(server_name, app_label)
                # These fields are request-level and must always be overlaid fresh.
                data.pop("active_connections", None)
                data.pop("latency_ms", None)
                snapshot[server_name] = data
            with self._cache_lock:
                self._metrics_cache = snapshot
                self._metrics_cache_updated_at = time.monotonic()
        finally:
            with self._cache_lock:
                self._refresh_in_progress = False
                if self._metrics_cache:
                    self._cache_ready.set()

    def _refresh_worker(self):
        try:
            self._refresh_kubernetes_metrics()
        except Exception as error:
            # Keep the last known snapshot if a background refresh fails.
            print(f"Warning: Resource metrics refresh failed; retaining cache: {error}")
            with self._cache_lock:
                self._refresh_in_progress = False
                if self._metrics_cache:
                    self._cache_ready.set()

    def get_all_metrics(self):
        """Return cached Kubernetes data with current application metrics.

        The first call obtains a snapshot synchronously. Later calls return the
        last snapshot immediately and schedule at most one background refresh
        when the cache expires, avoiding a Kubernetes API round-trip per request.
        """
        now = time.monotonic()
        need_initial_refresh = False
        with self._cache_lock:
            if not self._metrics_cache:
                if not self._refresh_in_progress:
                    self._refresh_in_progress = True
                    need_initial_refresh = True
            elif (now - self._metrics_cache_updated_at >= self.metrics_cache_ttl_seconds
                  and not self._refresh_in_progress):
                self._refresh_in_progress = True
                threading.Thread(
                    target=self._refresh_worker,
                    name="resource-metrics-refresh",
                    daemon=True,
                ).start()
            snapshot = copy.deepcopy(self._metrics_cache)

        if need_initial_refresh:
            try:
                self._refresh_kubernetes_metrics()
            except Exception as error:
                print(f"Warning: Initial resource metrics refresh failed: {error}")
            with self._cache_lock:
                snapshot = copy.deepcopy(self._metrics_cache)
        elif not self._cache_ready.is_set():
            # Concurrent requests during the very first snapshot wait briefly
            # instead of routing with an empty monitoring dictionary.
            self._cache_ready.wait(timeout=5.0)
            with self._cache_lock:
                snapshot = copy.deepcopy(self._metrics_cache)

        with self._cache_lock:
            app_metrics = copy.deepcopy(self.application_metrics)

        for server_name, data in snapshot.items():
            live = app_metrics.get(server_name, {})
            data["active_connections"] = live.get("active_connections", 0)
            data["latency_ms"] = live.get("latency_ms", 0)
        return snapshot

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
            with self._cache_lock:
                self.application_metrics[server_name]["active_connections"] = active_connections
                self.application_metrics[server_name]["latency_ms"] = latency_ms


# =============================================================
# TESTING
# =============================================================

if __name__ == "__main__":

    agent = ResourceMonitoringAgent()

    print(
        "\nKubernetes Resource Monitoring Agent Started\n"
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
                f"Restarts: "
                f"{data['restart_count']}"
            )

        print("-" * 120)

        time.sleep(5)