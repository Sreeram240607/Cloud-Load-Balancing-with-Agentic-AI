import os
import threading
import time
import random
import requests


# LOAD_BALANCER_URL = "http://localhost:8000"
LOAD_BALANCER_URL = os.environ.get(
    "LOAD_BALANCER_URL",
    "http://cloud-lb-agentic-ai.centralindia.cloudapp.azure.com"
)

NUMBER_OF_USERS = 100        # how many fake users
REQUESTS_PER_USER = 10       # requests sent by each user
MAX_AT_ONCE = 50             # at most this many requests run at the same moment
TIMEOUT_SECONDS = float(os.environ.get("TIMEOUT_SECONDS", "15"))
# TIMEOUT_SECONDS: if no answer arrives within this time, the request is
# given up and counted as failed, so the script can never hang forever.


# one gate that lets only MAX_AT_ONCE requests through at the same time
gate = threading.Semaphore(MAX_AT_ONCE)

# results of all users (protected by a lock because threads share it)
stats_lock = threading.Lock()
stats = {
    "sent": 0,
    "ok": 0,
    "http_error": 0,
    "timeout": 0,
    "other_error": 0,
    "total_seconds": 0.0,
}


def fake_user(user_id):

    session = requests.Session()   # reuses the connection for this user

    for i in range(REQUESTS_PER_USER):

        request_type = random.choice([
            "light",
            "medium",
            "heavy"
        ])

        result = "ok"
        started = time.time()

        with gate:

            try:

                if request_type == "light":

                    response = session.get(
                        f"{LOAD_BALANCER_URL}/light",
                        params={
                            "user": user_id,
                            "request": i + 1
                        },
                        timeout=TIMEOUT_SECONDS
                    )

                elif request_type == "medium":

                    payload = "M" * random.randint(
                        500,
                        1500
                    )

                    response = session.post(
                        f"{LOAD_BALANCER_URL}/medium",
                        params={
                            "user": user_id,
                            "request": i + 1
                        },
                        data=payload,
                        timeout=TIMEOUT_SECONDS
                    )

                else:

                    payload = "H" * random.randint(
                        3000,
                        8000
                    )

                    response = session.post(
                        f"{LOAD_BALANCER_URL}/heavy",
                        params={
                            "user": user_id,
                            "request": i + 1
                        },
                        data=payload,
                        timeout=TIMEOUT_SECONDS
                    )

                if response.ok:
                    print(
                        f"User {user_id} -> "
                        f"{request_type.upper()} -> "
                        f"Request {i + 1} Sent"
                    )
                else:
                    result = "http_error"
                    print(
                        f"User {user_id} -> "
                        f"{request_type.upper()} -> "
                        f"Request {i + 1} FAILED "
                        f"(HTTP {response.status_code})"
                    )

            except requests.exceptions.Timeout:

                result = "timeout"
                print(
                    f"User {user_id} -> "
                    f"{request_type.upper()} -> "
                    f"Request {i + 1} TIMEOUT "
                    f"(no answer in {TIMEOUT_SECONDS:.0f} s)"
                )

            except Exception as e:

                result = "other_error"
                print(
                    f"User {user_id} -> "
                    f"Error: {e}"
                )

        elapsed = time.time() - started

        with stats_lock:
            stats["sent"] += 1
            stats[result] += 1
            stats["total_seconds"] += elapsed

        time.sleep(
            random.uniform(0.05, 0.15)
        )


threads = []
start_time = time.time()

for i in range(NUMBER_OF_USERS):

    t = threading.Thread(
        target=fake_user,
        args=(i + 1,),
        daemon=True            # lets Ctrl+C stop the script
    )

    threads.append(t)
    t.start()


try:
    while any(t.is_alive() for t in threads):
        time.sleep(0.2)
except KeyboardInterrupt:
    print("\nStopped by user (Ctrl+C).")


total_time = time.time() - start_time

print(
    "\nAll fake users finished sending requests."
)

sent = stats["sent"]
failed = stats["http_error"] + stats["timeout"] + stats["other_error"]

print("\n========== SUMMARY ==========")
print(f"Requests sent        : {sent}")
print(f"Successful           : {stats['ok']}")
print(f"Failed (HTTP error)  : {stats['http_error']}")
print(f"Timed out            : {stats['timeout']}")
print(f"Other errors         : {stats['other_error']}")

if sent > 0:
    print(f"Success rate         : {stats['ok'] / sent * 100:.1f} %")
    print(f"Average time/request : {stats['total_seconds'] / sent * 1000:.0f} ms")
    print(f"Total time           : {total_time:.1f} s")
    print(f"Throughput           : {sent / total_time:.1f} requests/s")