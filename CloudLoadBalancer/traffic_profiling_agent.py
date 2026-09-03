import time
import statistics
from collections import deque


class TrafficProfilingAgent:

    def __init__(self, window_size=10):
        """
        window_size:
        Number of recent request-rate observations
        used for traffic-state classification.
        """

        self.rate_history = deque(maxlen=window_size)

    # ---------------------------------------------------------
    # 1. WORKLOAD TYPE CLASSIFICATION
    # ---------------------------------------------------------

    def classify_workload(self, endpoint, payload_size):

        payload_kb = payload_size / 1024

        # Heavy workload
        if endpoint == "/heavy" or payload_kb > 500:
            return "HEAVY_COMPUTE"

        # Medium workload
        elif endpoint == "/medium" or 10 <= payload_kb <= 500:
            return "MEDIUM_LOGIC"

        # Light workload
        elif endpoint == "/light" and payload_kb < 10:
            return "LIGHT_COMPUTE"

        # Default classification
        else:
            return "MEDIUM_LOGIC"

    # ---------------------------------------------------------
    # 2. TRAFFIC STATE CLASSIFICATION
    # ---------------------------------------------------------

    def classify_traffic_state(self, request_rate):

        # Store current rate
        self.rate_history.append(request_rate)

        # Not enough history yet
        if len(self.rate_history) < 3:
            return "NORMAL", 0.0

        # Calculate variance
        variance = statistics.pvariance(self.rate_history)

        # -----------------------------------------------------
        # NORMAL
        # -----------------------------------------------------

        if request_rate < 10:
            state = "NORMAL"

        # -----------------------------------------------------
        # HIGH VOLUME
        # -----------------------------------------------------

        elif variance < 10:
            state = "HIGH_VOLUME"

        # -----------------------------------------------------
        # BURST
        # -----------------------------------------------------

        else:
            state = "BURST"

        return state, variance

    # ---------------------------------------------------------
    # 3. COMPLETE PROFILING
    # ---------------------------------------------------------

    def profile_request(
        self,
        endpoint,
        payload_size,
        request_rate
    ):

        workload_type = self.classify_workload(
            endpoint,
            payload_size
        )

        traffic_state, variance = self.classify_traffic_state(
            request_rate
        )

        return {
            "workload_type": workload_type,
            "traffic_state": traffic_state,
            "request_rate": round(request_rate, 2),
            "rate_variance": round(variance, 2),
            "endpoint": endpoint,
            "payload_size": payload_size
        }