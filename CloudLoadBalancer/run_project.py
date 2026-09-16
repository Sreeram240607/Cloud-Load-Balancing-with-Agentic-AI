import subprocess
import sys
import time
import os

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

python_executable = sys.executable

processes = []


def start_program(filename):
    print(f"Starting {filename}...", flush=True)

    process = subprocess.Popen(
        [python_executable, filename],
        cwd=PROJECT_DIR
    )

    processes.append(process)


try:
    # Start the load balancer first
    start_program("load_balancer.py")

    # Give the load balancer time to start
    time.sleep(3)

    # Start fake users
    start_program("fakeuser.py")

    print("\nAll required programs are running.", flush=True)
    print("Press CTRL+C to stop the project.\n", flush=True)

    # Keep this launcher running
    while True:
        time.sleep(1)

except KeyboardInterrupt:
    print("\nStopping project...", flush=True)

    for process in processes:
        process.terminate()

    for process in processes:
        process.wait()

    print("Project stopped.")