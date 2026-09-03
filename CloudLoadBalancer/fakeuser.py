import threading
import time
import random
import requests


LOAD_BALANCER_URL = "http://localhost:8000"


def fake_user(user_id):

    for i in range(10):

        request_type = random.choice([
            "light",
            "medium",
            "heavy"
        ])

        try:

            if request_type == "light":

                response = requests.get(
                    f"{LOAD_BALANCER_URL}/light",
                    params={
                        "user": user_id,
                        "request": i + 1
                    }
                )

            elif request_type == "medium":

                payload = "M" * random.randint(
                    500,
                    1500
                )

                response = requests.post(
                    f"{LOAD_BALANCER_URL}/medium",
                    params={
                        "user": user_id,
                        "request": i + 1
                    },
                    data=payload
                )

            else:

                payload = "H" * random.randint(
                    3000,
                    8000
                )

                response = requests.post(
                    f"{LOAD_BALANCER_URL}/heavy",
                    params={
                        "user": user_id,
                        "request": i + 1
                    },
                    data=payload
                )

            print(
                f"User {user_id} -> "
                f"{request_type.upper()} -> "
                f"Request {i + 1} Sent"
            )

        except Exception as e:

            print(
                f"User {user_id} -> "
                f"Error: {e}"
            )

        time.sleep(
            random.uniform(0.05, 0.15)
        )


threads = []

number_of_users = 1000

for i in range(number_of_users):

    t = threading.Thread(
        target=fake_user,
        args=(i + 1,)
    )

    threads.append(t)
    t.start()


for t in threads:
    t.join()


print(
    "\nAll fake users finished sending requests."
)   