from flask import Flask, request
import os
import time

app = Flask(__name__)

# Extra delay added to every request, in milliseconds.
# Used by the experiment to make this server "slow" on purpose.
# Set with:  kubectl set env deployment/server2 EXTRA_DELAY_MS=600
EXTRA_DELAY = float(os.environ.get("EXTRA_DELAY_MS", "0")) / 1000.0


@app.route("/light", methods=["GET"])
def light():
    time.sleep(EXTRA_DELAY)

    return "Server 2 processed LIGHT request"


@app.route("/medium", methods=["POST"])
def medium():
    data = request.get_data()

    # Moderate processing
    time.sleep(0.1 + EXTRA_DELAY)

    return f"Server 2 processed MEDIUM request ({len(data)} bytes)"


@app.route("/heavy", methods=["POST"])
def heavy():
    data = request.get_data()

    # Heavier processing
    time.sleep(0.3 + EXTRA_DELAY)

    return f"Server 2 processed HEAVY request ({len(data)} bytes)"


@app.route("/")
def home():
    return "Hello from Server 2"


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000
    )