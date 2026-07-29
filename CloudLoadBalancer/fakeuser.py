import threading
import time
import random
import requests

def fake_user(user_id):
    for i in range(10):
        try:
            response = requests.get(
                                        "http://localhost:8000",
                                        params={"user": i + 1}
                                    )
            # print(f"User {user_id} -> Request {i+1} -> {response.text}")
            print(f"User {user_id} -> Request {i+1} Sent")
        except Exception as e:
            print(f"User {user_id} -> Error: {e}")

        time.sleep(random.uniform(0.5, 2))

threads = []

number_of_users = 20

for i in range(number_of_users):
    t = threading.Thread(target=fake_user, args=(i+1,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()

print("\nAll fake users finished sending requests.")