import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter

# Target the updated LOCAL app, not the Kubernetes deployment.
BASE_URL = "http://localhost:8001"
TOTAL_REQUESTS = 501
CONCURRENT_WORKERS = 5  # Current test file uses 5; prior baseline worker count is unconfirmed.
SLA_LIMIT_MS = 500.0
TIMEOUT_SECONDS = 15
REQUESTS = [("GET", "/light"), ("POST", "/medium"), ("POST", "/heavy")]


def get_sla_statistics():
    response = requests.get(BASE_URL + "/metrics", timeout=5)
    response.raise_for_status()
    stats = response.json().get("sla_statistics", {})
    required = ("total_requests", "sla_met", "sla_violated")
    if not all(key in stats for key in required):
        raise ValueError("/metrics is missing expected sla_statistics fields")
    return {
        "total_requests": int(stats["total_requests"]),
        "sla_met": int(stats["sla_met"]),
        "sla_violated": int(stats["sla_violated"]),
        "average_latency_ms": float(stats.get("average_latency_ms", 0.0)),
    }


def send_request(number):
    method, endpoint = REQUESTS[(number - 1) % len(REQUESTS)]
    start = time.perf_counter()
    try:
        response = requests.request(method, BASE_URL + endpoint, timeout=TIMEOUT_SECONDS)
        elapsed = (time.perf_counter() - start) * 1000
        body = response.text.strip()
        server = body.split(" processed ")[0] if " processed " in body else "Unknown"
        return {"request": number, "endpoint": endpoint, "status": response.status_code,
                "latency_ms": round(elapsed, 2), "server": server,
                "success": response.status_code == 200, "error": ""}
    except requests.RequestException as error:
        elapsed = (time.perf_counter() - start) * 1000
        return {"request": number, "endpoint": endpoint, "status": "ERROR",
                "latency_ms": round(elapsed, 2), "server": "Unknown",
                "success": False, "error": str(error)}


def main():
    print("=" * 68)
    print("UPDATED LOCAL LOAD BALANCER - PERFORMANCE BENCHMARK")
    print(f"Target: {BASE_URL} | Requests: {TOTAL_REQUESTS} | Workers: {CONCURRENT_WORKERS}")
    print(f"SLA limit: {SLA_LIMIT_MS:.0f} ms")
    print("=" * 68)
    try:
        before = get_sla_statistics()
    except (requests.RequestException, ValueError, TypeError) as error:
        print("Could not read /metrics. Confirm the local app is running on port 8001.")
        print(f"Details: {error}")
        return

    start = time.perf_counter()
    results = []
    with ThreadPoolExecutor(max_workers=CONCURRENT_WORKERS) as executor:
        futures = [executor.submit(send_request, n) for n in range(1, TOTAL_REQUESTS + 1)]
        for future in as_completed(futures):
            item = future.result()
            results.append(item)
            print(f"Request {item['request']:03d} | {item['endpoint']:7s} | HTTP {item['status']} | "
                  f"{item['latency_ms']:8.2f} ms | {item['server']}")

    elapsed_s = time.perf_counter() - start
    results.sort(key=lambda item: item["request"])
    successful = [r for r in results if r["success"]]
    failed = [r for r in results if not r["success"]]
    latencies = [r["latency_ms"] for r in results]
    counts = Counter(r["server"] for r in successful if r["server"] != "Unknown")

    print("\nCLIENT-SIDE SUMMARY")
    print(f"Total requests: {len(results)}")
    print(f"Successful: {len(successful)} | Failed: {len(failed)}")
    print(f"HTTP success rate: {len(successful) / len(results) * 100:.2f}%")
    print(f"Total time: {elapsed_s:.2f} s")
    print(f"Throughput: {len(results) / elapsed_s:.2f} requests/s")
    if latencies:
        print(f"Average client latency: {sum(latencies) / len(latencies):.2f} ms")
        print(f"Maximum client latency: {max(latencies):.2f} ms")
        print(f"Client latency <= {SLA_LIMIT_MS:.0f} ms: "
              f"{sum(x <= SLA_LIMIT_MS for x in latencies) / len(latencies) * 100:.2f}%")
    print("Successful responses by server:")
    for server, count in sorted(counts.items()):
        print(f"  {server}: {count}")

    try:
        after = get_sla_statistics()
        total = after["total_requests"] - before["total_requests"]
        met = after["sla_met"] - before["sla_met"]
        violated = after["sla_violated"] - before["sla_violated"]
        print("\nAPPLICATION SLA SUMMARY (difference before/after test)")
        print(f"Requests counted by app: {total}")
        print(f"SLA met: {met} | SLA violated: {violated}")
        if total > 0:
            print(f"Application SLA compliance: {met / total * 100:.2f}%")
            old_sum = before["average_latency_ms"] * before["total_requests"]
            new_sum = after["average_latency_ms"] * after["total_requests"]
            print(f"Application average latency: {(new_sum - old_sum) / total:.2f} ms")
        else:
            print("Could not isolate this run's SLA stats; check whether the app recorded the requests.")
    except (requests.RequestException, ValueError, TypeError, KeyError) as error:
        print(f"Could not read final application SLA metrics: {error}")

    if failed:
        print("Failed request details:")
        for item in failed:
            print(f"  Request {item['request']}: HTTP {item['status']} | {item['error']}")
    print("Note: client latency includes HTTP round-trip overhead; application SLA stats are better for baseline comparison.")


if __name__ == "__main__":
    main()
