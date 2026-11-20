"""
Let the router forget a server's recent SLA violations, so that it will
consider that server again (for example after the server was slow on
purpose during an experiment and has been fixed).

Usage
-----
    python reset_server_history.py "Server 3"              last 3 hours
    python reset_server_history.py "Server 3" --hours 6

Only rows for that server with status SLA_VIOLATED inside the time window
are deleted. Restart the load balancer afterwards so it reloads its memory:
    kubectl rollout restart deployment/load-balancer
"""

import sys

import db_backup


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 1

    server = argv[1]
    hours = 3

    if "--hours" in argv:
        hours = int(argv[argv.index("--hours") + 1])

    connection = db_backup.connect()
    try:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM agent_experiences "
            "WHERE selected_server = %s AND sla_status = %s "
            "AND created_at > NOW() - INTERVAL %s HOUR",
            (server, "SLA_VIOLATED", hours),
        )
        deleted = cursor.rowcount
        connection.commit()
    finally:
        connection.close()

    print(f"Removed {deleted} recent SLA_VIOLATED rows for {server} "
          f"(last {hours} hours).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
