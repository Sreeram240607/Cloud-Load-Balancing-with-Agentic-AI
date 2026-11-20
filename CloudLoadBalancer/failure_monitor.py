import threading
import time
from collections import deque


class FailureMonitor:
    """
    Failure Monitoring Agent

    Watches the result of every backend call and decides whether a
    server may receive traffic.

    Rules
    -----
    1. A failure is a timeout, a connection error, or an HTTP 5xx reply.
    2. After `failure_threshold` failures IN A ROW, the server is marked
       UNHEALTHY and receives no traffic for `cooldown_seconds`.
    3. When the cooldown ends the server is RECOVERING: it may receive
       traffic again. If the next request succeeds it becomes HEALTHY.
       If it fails, it is blocked for another cooldown immediately.
    4. Any success resets the consecutive-failure counter.
    """

    def __init__(self, failure_threshold=3, cooldown_seconds=10.0):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds

        self._lock = threading.Lock()
        self._servers = {}

        # Latest failure / recovery events, shown in /metrics
        self._events = deque(maxlen=50)

    # ----------------------------------------------------
    # Internal helpers
    # ----------------------------------------------------

    def _get(self, server_name):
        if server_name not in self._servers:
            self._servers[server_name] = {
                "consecutive_failures": 0,
                "total_failures": 0,
                "total_successes": 0,
                "opened_at": None,
                "last_error": None,
            }
        return self._servers[server_name]

    def _add_event(self, server_name, event, detail=""):
        self._events.append({
            "time": time.strftime("%H:%M:%S"),
            "server": server_name,
            "event": event,
            "detail": detail,
        })

    # ----------------------------------------------------
    # Used by the router
    # ----------------------------------------------------

    def is_available(self, server_name):
        """True if the server may receive traffic right now."""
        with self._lock:
            data = self._get(server_name)

            if data["opened_at"] is None:
                return True

            return (
                time.monotonic() - data["opened_at"]
                >= self.cooldown_seconds
            )

    # ----------------------------------------------------
    # Results reported by the load balancer
    # ----------------------------------------------------

    def record_success(self, server_name):
        with self._lock:
            data = self._get(server_name)

            data["total_successes"] += 1
            data["consecutive_failures"] = 0

            if data["opened_at"] is not None:
                data["opened_at"] = None
                self._add_event(server_name, "RECOVERED")

    def record_failure(self, server_name, reason=""):
        with self._lock:
            data = self._get(server_name)

            data["total_failures"] += 1
            data["consecutive_failures"] += 1
            data["last_error"] = str(reason)[:200]

            if data["consecutive_failures"] < self.failure_threshold:
                return

            now = time.monotonic()

            if data["opened_at"] is None:
                # First time the threshold is reached.
                data["opened_at"] = now
                self._add_event(
                    server_name,
                    "MARKED_UNHEALTHY",
                    data["last_error"]
                )

            elif now - data["opened_at"] >= self.cooldown_seconds:
                # The server was RECOVERING and failed again.
                data["opened_at"] = now
                self._add_event(
                    server_name,
                    "RECOVERY_FAILED",
                    data["last_error"]
                )

            # Otherwise: late failures from requests that were already
            # in flight when the server was marked unhealthy are ignored.

    # ----------------------------------------------------
    # Status for /metrics
    # ----------------------------------------------------

    def get_status(self):
        now = time.monotonic()

        with self._lock:
            servers = {}

            for name, data in self._servers.items():

                if data["opened_at"] is None:
                    status = "HEALTHY"
                    retry_in = 0.0

                else:
                    remaining = (
                        self.cooldown_seconds
                        - (now - data["opened_at"])
                    )

                    if remaining > 0:
                        status = "UNHEALTHY"
                        retry_in = round(remaining, 1)
                    else:
                        status = "RECOVERING"
                        retry_in = 0.0

                servers[name] = {
                    "status": status,
                    "consecutive_failures":
                        data["consecutive_failures"],
                    "total_failures": data["total_failures"],
                    "total_successes": data["total_successes"],
                    "retry_in_seconds": retry_in,
                    "last_error": data["last_error"],
                }

            return {
                "failure_threshold": self.failure_threshold,
                "cooldown_seconds": self.cooldown_seconds,
                "servers": servers,
                "recent_events": list(self._events),
            }