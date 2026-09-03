from flask import Flask, request
import time

app = Flask(__name__)


@app.route("/light", methods=["GET"])
def light():
    return "Server 1 processed LIGHT request"


@app.route("/medium", methods=["POST"])
def medium():
    data = request.get_data()

    # Moderate processing
    time.sleep(0.1)

    return f"Server 1 processed MEDIUM request ({len(data)} bytes)"


@app.route("/heavy", methods=["POST"])
def heavy():
    data = request.get_data()

    # Heavier processing
    time.sleep(0.3)

    return f"Server 1 processed HEAVY request ({len(data)} bytes)"


@app.route("/")
def home():
    return "Hello from Server 1"


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000
    )