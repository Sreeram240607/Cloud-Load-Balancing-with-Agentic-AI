import time
import threading
from collections import deque


class TrafficCollector:

    def __init__(self, rate_window=10):
        self.rate_window = rate_window

        self.total_requests = 0
        self.active_requests = 0

        # Stores arrival timestamps for calculating RPS
        self.request_timestamps = deque()

        # Stores raw request records
        self.request_records = deque(maxlen=1000)

        self.lock = threading.Lock()

    def request_started(self, method, endpoint, payload_size):
        """
        Record raw information when a request enters
        the load balancer.
        """

        current_time = time.time()

        with self.lock:

            self.total_requests += 1
            self.active_requests += 1

            self.request_timestamps.append(current_time)

            self._remove_old_timestamps(current_time)

            request_rate = self._calculate_request_rate()

            request_record = {
                "request_id": self.total_requests,
                "timestamp": current_time,
                "method": method,
                "endpoint": endpoint,
                "payload_size": payload_size,
                "request_rate": request_rate,
                "active_requests": self.active_requests
            }

            self.request_records.append(request_record)

            return request_record

    def request_finished(self):
        """
        Called when the request leaves the load balancer.
        """

        with self.lock:

            if self.active_requests > 0:
                self.active_requests -= 1

    def _remove_old_timestamps(self, current_time):

        while (
            self.request_timestamps
            and current_time - self.request_timestamps[0]
            > self.rate_window
        ):
            self.request_timestamps.popleft()

    def _calculate_request_rate(self):

        if len(self.request_timestamps) <= 1:
            return float(len(self.request_timestamps))

        duration = (
            self.request_timestamps[-1]
            - self.request_timestamps[0]
        )

        if duration <= 0:
            return float(len(self.request_timestamps))

        return round(
            len(self.request_timestamps) / duration,
            2
        )

    def get_current_metrics(self):

        with self.lock:

            current_time = time.time()

            self._remove_old_timestamps(current_time)

            return {
                "total_requests": self.total_requests,
                "active_requests": self.active_requests,
                "request_rate": self._calculate_request_rate()
            }

    def get_recent_records(self, count=20):

        with self.lock:
            return list(self.request_records)[-count:]