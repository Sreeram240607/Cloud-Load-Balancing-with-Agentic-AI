"""
Experiment: Agentic AI router vs traditional round-robin.

For each scenario the same fake-user traffic (same random seed) is sent to
the load balancer twice, once in each routing mode, and the results are
compared:

    normal        all servers healthy
    server_down   Server 3 cannot be reached
    slow_server   Server 3 is slow (+600 ms on every request)

Metrics are measured by the fake users (client side, end to end):
    SLA compliance  % of requests that succeeded AND took <= 500 ms
    p95 latency     95% of successful requests were faster than this
    failed requests % of requests that returned an error

Usage
-----
    python run_experiment.py                          full experiment
    python run_experiment.py --repeats 1 --users 20   quick test
    python run_experiment.py --scenarios normal       one scenario only

Against Azure (set the token first in CMD:  set ADMIN_TOKEN=your token):
    python run_experiment.py --url http://sreer-cloudlb.centralindia.cloudapp.azure.com --out results_azure

Requirements
------------
    pip install requests matplotlib
    kubectl port-forward service/load-balancer-service 8000:8000   (running)
    The server images rebuilt with redeploy-servers.ps1 (for slow_server)

Results are written to the "results" folder (CSV files and PNG graphs).
"""

import argparse
import csv
import json
import os
import random
import re
import statistics
import subprocess
import sys
import threading
import time
from collections import Counter

import requests


LB_URL = "http://localhost:8000"
SLA_MS = 500


def admin_headers():
    """The load balancer on Azure needs the header X-Admin-Token to change
    the routing mode. The token is read from the environment variable
    ADMIN_TOKEN (or ADMINTOKEN). Locally no token is needed."""
    token = os.environ.get("ADMIN_TOKEN") or os.environ.get("ADMINTOKEN") or ""
    return {"X-Admin-Token": token} if token else {}

MODES = ["round_robin", "agentic"]

MODE_LABELS = {
    "round_robin": "Round-robin (traditional)",
    "agentic": "Agentic AI router",
}

MODE_COLORS = {
    "round_robin": "#9e9e9e",
    "agentic": "#2e7d32",
}

SCENARIOS = [
    ("normal", "All servers healthy"),
    ("server_down", "Server 3 down"),
    ("slow_server", "Server 3 slow (+600 ms)"),
]

SERVER_NAMES = ["Server 1", "Server 2", "Server 3"]


# ============================================================
# SCENARIO CONTROL (uses kubectl)
# ============================================================

class KubectlController:
    """Creates and removes the failure scenarios in the cluster."""

    def __init__(self, slow_ms=600):
        self.slow_ms = slow_ms
        self._saved_selector = None

    def _kubectl(self, *args):
        result = subprocess.run(
            ["kubectl", *args], capture_output=True, text=True
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"kubectl {' '.join(args)} failed: {result.stderr.strip()}"
            )
        return result.stdout.strip()

    def setup(self, scenario):
        if scenario == "slow_server":
            self._kubectl(
                "set", "env", "deployment/server3",
                f"EXTRA_DELAY_MS={self.slow_ms}"
            )
            self._kubectl(
                "rollout", "status", "deployment/server3", "--timeout=180s"
            )
            time.sleep(10)

        elif scenario == "server_down":
            self._saved_selector = self._kubectl(
                "get", "service", "server3-service",
                "-o", "jsonpath={.spec.selector}"
            )
            self._kubectl(
                "patch", "service", "server3-service", "-p",
                json.dumps({"spec": {"selector": {"app": "nothing"}}})
            )
            time.sleep(5)

    def finish(self, scenarios):
        """After the experiment: let the router forget the slow period.

        Without this the router keeps avoiding Server 3, because a server
        that receives no traffic can never prove that it is fast again.
        """
        if "slow_server" not in scenarios:
            return
        print("\nCleanup: the router forgets Server 3's slow period...")
        print(self._kubectl(
            "exec", "deployment/load-balancer", "--",
            "python", "reset_server_history.py", "Server 3", "--hours", "3"
        ))
        self._kubectl("rollout", "restart", "deployment/load-balancer")
        self._kubectl(
            "rollout", "status", "deployment/load-balancer", "--timeout=180s"
        )
        print("Load balancer restarted. If you use kubectl port-forward, "
              "START IT AGAIN. A public address keeps working.")

    def teardown(self, scenario):
        if scenario == "slow_server":
            self._kubectl(
                "set", "env", "deployment/server3", "EXTRA_DELAY_MS=0"
            )
            self._kubectl(
                "rollout", "status", "deployment/server3", "--timeout=180s"
            )
            time.sleep(10)

        elif scenario == "server_down":
            selector = json.loads(self._saved_selector or '{"app": "server3"}')
            self._kubectl(
                "patch", "service", "server3-service", "-p",
                json.dumps({"spec": {"selector": selector}})
            )
            time.sleep(5)


# ============================================================
# LOAD GENERATION
# ============================================================

def parse_server(text):
    match = re.match(r"Server (\d)", text or "")
    return f"Server {match.group(1)}" if match else "-"


def run_load(users, per_user, seed, think=(0.05, 0.15)):
    """Send traffic like the fake-user script and record every request."""

    rows = []
    lock = threading.Lock()

    def fake_user(user_id):
        rng = random.Random(seed * 1000 + user_id)
        session = requests.Session()
        local = []

        for i in range(per_user):
            kind = rng.choice(["light", "medium", "heavy"])
            params = {"user": user_id, "request": i + 1}

            started = time.perf_counter()
            status = 0
            server = "-"

            try:
                if kind == "light":
                    response = session.get(
                        f"{LB_URL}/light", params=params, timeout=10
                    )
                elif kind == "medium":
                    response = session.post(
                        f"{LB_URL}/medium", params=params,
                        data="M" * rng.randint(500, 1500), timeout=10
                    )
                else:
                    response = session.post(
                        f"{LB_URL}/heavy", params=params,
                        data="H" * rng.randint(3000, 8000), timeout=10
                    )
                status = response.status_code
                server = parse_server(response.text)
            except requests.RequestException:
                status = 0

            latency_ms = (time.perf_counter() - started) * 1000

            local.append({
                "user": user_id,
                "type": kind,
                "status": status,
                "server": server,
                "latency_ms": round(latency_ms, 2),
            })

            time.sleep(rng.uniform(*think))

        with lock:
            rows.extend(local)

    threads = [
        threading.Thread(target=fake_user, args=(u + 1,))
        for u in range(users)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    return rows


def percentile(sorted_values, pct):
    if not sorted_values:
        return 0.0
    rank = max(1, int(round(pct / 100.0 * len(sorted_values) + 0.4999)))
    return sorted_values[min(rank, len(sorted_values)) - 1]


def summarize(rows):
    total = len(rows)
    ok = [r for r in rows if 200 <= r["status"] < 300]
    met = [r for r in ok if r["latency_ms"] <= SLA_MS]
    latencies = sorted(r["latency_ms"] for r in ok)
    per_server = Counter(r["server"] for r in ok)

    return {
        "total": total,
        "failed_pct": 100.0 * (total - len(ok)) / total if total else 0.0,
        "compliance_pct": 100.0 * len(met) / total if total else 0.0,
        "mean_ms": statistics.fmean(latencies) if latencies else 0.0,
        "p95_ms": percentile(latencies, 95),
        "share": {
            name: (100.0 * per_server.get(name, 0) / len(ok)) if ok else 0.0
            for name in SERVER_NAMES
        },
    }


# ============================================================
# LOAD BALANCER MODE
# ============================================================

def set_mode(mode):
    try:
        response = requests.post(
            f"{LB_URL}/admin/mode", json={"mode": mode}, timeout=10,
            headers=admin_headers()
        )
    except requests.RequestException as error:
        raise RuntimeError(
            f"Cannot reach the load balancer at {LB_URL}. "
            f"Is the port-forward running? ({error})"
        )
    if response.status_code == 401:
        raise RuntimeError(
            "The load balancer refused the admin token (HTTP 401). "
            "In CMD run:  set ADMIN_TOKEN=your token   and start again."
        )
    if response.status_code != 200 or response.json().get("mode") != mode:
        raise RuntimeError(
            "The load balancer does not support /admin/mode. "
            "Rebuild and redeploy it with the newest load_balancer.py."
        )


def preflight_slow_server():
    """Stop early if Server 3 is not actually slower."""
    set_mode("round_robin")

    latencies = {name: [] for name in SERVER_NAMES}
    for _ in range(30):
        started = time.perf_counter()
        try:
            response = requests.get(f"{LB_URL}/light", timeout=10)
            server = parse_server(response.text)
        except requests.RequestException:
            continue
        if server in latencies:
            latencies[server].append((time.perf_counter() - started) * 1000)

    def median(values):
        return statistics.median(values) if values else 0.0

    slow = median(latencies["Server 3"])
    others = median(latencies["Server 1"] + latencies["Server 2"])

    if slow < others + 300:
        raise RuntimeError(
            f"Server 3 does not look slower (median {slow:.0f} ms vs "
            f"{others:.0f} ms for the others). Rebuild the server images "
            "with redeploy-servers.ps1 first."
        )
    print(f"  Preflight OK: Server 3 median {slow:.0f} ms vs {others:.0f} ms")


# ============================================================
# EXPERIMENT
# ============================================================

def run_all(controller, users, per_user, repeats, out_dir, scenarios,
            cleanup=True):
    os.makedirs(out_dir, exist_ok=True)

    set_mode("agentic")  # also checks the load balancer is reachable

    raw_rows = []
    summaries = []
    labels = dict(SCENARIOS)

    try:
        for s_index, (scenario, _) in enumerate(SCENARIOS):

            if scenario not in scenarios:
                continue

            print(f"\n=== Scenario: {labels[scenario]} ===")
            controller.setup(scenario)

            try:
                if scenario == "slow_server":
                    preflight_slow_server()

                # Warm-up (not counted): lets the router learn and
                # opens connections for both modes.
                for mode in MODES:
                    set_mode(mode)
                    run_load(20, 5, seed=999)

                for rep in range(repeats):
                    seed = 1000 * (s_index + 1) + rep

                    # Alternate the order so neither mode always goes first.
                    order = MODES if rep % 2 == 0 else list(reversed(MODES))

                    for mode in order:
                        set_mode(mode)
                        rows = run_load(users, per_user, seed)
                        summary = summarize(rows)

                        for row in rows:
                            raw_rows.append(
                                {"scenario": scenario, "mode": mode,
                                 "repeat": rep + 1, **row}
                            )

                        summaries.append({
                            "scenario": scenario, "mode": mode,
                            "repeat": rep + 1, **summary
                        })

                        print(
                            f"  run {rep + 1}/{repeats} "
                            f"{MODE_LABELS[mode]:<27} "
                            f"SLA {summary['compliance_pct']:5.1f}% | "
                            f"p95 {summary['p95_ms']:6.0f} ms | "
                            f"failed {summary['failed_pct']:4.1f}%"
                        )
            finally:
                controller.teardown(scenario)

    finally:
        try:
            set_mode("agentic")
        except RuntimeError:
            pass

    write_csv(raw_rows, summaries, out_dir)
    make_charts(summaries, out_dir)
    print_table(summaries, scenarios)
    print(f"\nResults and graphs saved in: {os.path.abspath(out_dir)}")

    if cleanup and hasattr(controller, "finish"):
        try:
            controller.finish(scenarios)
        except RuntimeError as error:
            print(f"\nWARNING: cleanup failed: {error}")
            print("Your results are safe. See the instructions to run "
                  "reset_server_history.py by hand.")


def write_csv(raw_rows, summaries, out_dir):
    if raw_rows:
        with open(os.path.join(out_dir, "raw_requests.csv"), "w",
                  newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(raw_rows[0].keys()))
            writer.writeheader()
            writer.writerows(raw_rows)

    if summaries:
        fields = ["scenario", "mode", "repeat", "total", "compliance_pct",
                  "failed_pct", "mean_ms", "p95_ms"] + \
                 [f"share_{n.replace(' ', '').lower()}" for n in SERVER_NAMES]
        with open(os.path.join(out_dir, "summary.csv"), "w",
                  newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for s in summaries:
                row = {k: (round(s[k], 2) if isinstance(s[k], float) else s[k])
                       for k in fields if k in s}
                for n in SERVER_NAMES:
                    row[f"share_{n.replace(' ', '').lower()}"] = \
                        round(s["share"][n], 2)
                writer.writerow(row)


# ============================================================
# AGGREGATION AND GRAPHS
# ============================================================

def aggregate(summaries, scenario, mode, key):
    values = []
    for s in summaries:
        if s["scenario"] == scenario and s["mode"] == mode:
            values.append(s["share"][key] if key in SERVER_NAMES else s[key])
    if not values:
        return 0.0, 0.0
    mean = statistics.fmean(values)
    std = statistics.pstdev(values) if len(values) > 1 else 0.0
    return mean, std


def print_table(summaries, scenarios):
    labels = dict(SCENARIOS)
    print("\nSummary (mean of the repeats)")
    print(f"{'Scenario':<26}{'Mode':<28}{'SLA %':>8}{'p95 ms':>9}{'Failed %':>10}")
    for scenario, _ in SCENARIOS:
        if scenario not in scenarios:
            continue
        for mode in MODES:
            c, _ = aggregate(summaries, scenario, mode, "compliance_pct")
            p, _ = aggregate(summaries, scenario, mode, "p95_ms")
            f, _ = aggregate(summaries, scenario, mode, "failed_pct")
            print(f"{labels[scenario]:<26}{MODE_LABELS[mode]:<28}"
                  f"{c:8.1f}{p:9.0f}{f:10.1f}")


def make_charts(summaries, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    present = [s for s, _ in SCENARIOS
               if any(x["scenario"] == s for x in summaries)]
    labels = dict(SCENARIOS)
    names = [labels[s] for s in present]

    def grouped(ax, key, title, ylabel, ylim=None, hline=None, fmt="{:.1f}"):
        width = 0.36
        xs = range(len(present))
        for offset, mode in zip((-width / 2, width / 2), MODES):
            means, errs = [], []
            for scenario in present:
                m, e = aggregate(summaries, scenario, mode, key)
                means.append(m)
                errs.append(e)
            bars = ax.bar([x + offset for x in xs], means, width,
                          yerr=errs, capsize=4,
                          color=MODE_COLORS[mode], label=MODE_LABELS[mode])
            for bar, value in zip(bars, means):
                ax.annotate(fmt.format(value),
                            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                            ha="center", va="bottom", fontsize=9,
                            xytext=(0, 3), textcoords="offset points")
        if hline is not None:
            ax.axhline(hline, color="#c62828", linestyle="--", linewidth=1)
            ax.annotate(f"SLA limit {hline} ms", (len(present) - 0.5, hline),
                        ha="right", va="bottom", color="#c62828", fontsize=9)
        ax.set_xticks(list(xs))
        ax.set_xticklabels(names)
        ax.set_title(title)
        ax.set_ylabel(ylabel)
        if ylim:
            ax.set_ylim(*ylim)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
        ax.grid(axis="y", alpha=0.3)

    def share(ax, scenario):
        width = 0.36
        xs = range(len(SERVER_NAMES))
        for offset, mode in zip((-width / 2, width / 2), MODES):
            means = [aggregate(summaries, scenario, mode, n)[0]
                     for n in SERVER_NAMES]
            bars = ax.bar([x + offset for x in xs], means, width,
                          color=MODE_COLORS[mode], label=MODE_LABELS[mode])
            for bar, value in zip(bars, means):
                ax.annotate(f"{value:.0f}%",
                            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                            ha="center", va="bottom", fontsize=9,
                            xytext=(0, 3), textcoords="offset points")
        ax.set_xticks(list(xs))
        ax.set_xticklabels(SERVER_NAMES)
        ax.set_ylim(0, 100)
        ax.set_ylabel("% of successful requests")
        ax.set_title(f"Where the requests went: {labels[scenario]}")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8, frameon=False)
        ax.grid(axis="y", alpha=0.3)

    charts = [
        ("1_sla_compliance.png",
         lambda ax: grouped(ax, "compliance_pct", "SLA compliance (higher is better)",
                            "% of requests within 500 ms", ylim=(0, 110))),
        ("2_p95_latency.png",
         lambda ax: grouped(ax, "p95_ms", "p95 latency (lower is better)",
                            "milliseconds", hline=SLA_MS, fmt="{:.0f}")),
        ("3_failed_requests.png",
         lambda ax: grouped(ax, "failed_pct", "Failed requests (lower is better)",
                            "% of requests", ylim=(0, 100))),
    ]
    if "slow_server" in present:
        charts.append(("4_requests_per_server_slow.png",
                       lambda ax: share(ax, "slow_server")))

    for filename, draw in charts:
        fig, ax = plt.subplots(figsize=(8, 5))
        draw(ax)
        fig.tight_layout()
        fig.savefig(os.path.join(out_dir, filename), dpi=150)
        plt.close(fig)

    rows = 2 if len(charts) > 2 else 1
    fig, axes = plt.subplots(rows, 2, figsize=(14, 5 * rows))
    axes = axes.flatten() if hasattr(axes, "flatten") else [axes]
    for ax, (_, draw) in zip(axes, charts):
        draw(ax)
    for ax in axes[len(charts):]:
        ax.axis("off")
    fig.suptitle("Agentic AI router vs round-robin", fontsize=14)
    fig.tight_layout()
    fig.savefig(os.path.join(out_dir, "all_results.png"), dpi=150)
    plt.close(fig)


# ============================================================
# COMMAND LINE
# ============================================================

def main():
    global LB_URL

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--url", default=LB_URL, help="load balancer URL")
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--per-user", type=int, default=10)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--slow-ms", type=int, default=600)
    parser.add_argument("--out", default="results")
    parser.add_argument("--no-cleanup", action="store_true",
                        help="do not reset Server 3 history afterwards")
    parser.add_argument("--scenarios", nargs="+",
                        default=[s for s, _ in SCENARIOS],
                        choices=[s for s, _ in SCENARIOS])
    args = parser.parse_args()

    LB_URL = args.url.rstrip("/")

    try:
        run_all(KubectlController(args.slow_ms), args.users, args.per_user,
                args.repeats, args.out, args.scenarios,
                cleanup=not args.no_cleanup)
    except RuntimeError as error:
        print(f"\nERROR: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())