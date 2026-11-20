import json
import os
import threading
import re
import queue
import time
from mysql.connector import pooling, Error as MySQLError


class AgentMemory:
    """Persist routing experiences in MySQL and keep a fast in-memory cache.

    Configuration is supplied through environment variables:
      MYSQL_HOST (default localhost), MYSQL_PORT (3306), MYSQL_USER (root),
      MYSQL_PASSWORD (default empty), MYSQL_DATABASE (cloud_load_balancer).
      AGENT_MEMORY_PATH optionally points to the legacy JSON file to import once.
    """

    def __init__(self, storage_path=None):
        self.storage_path = storage_path or os.environ.get(
            "AGENT_MEMORY_PATH", "agent_memory.json"
        )
        self.experiences = []
        self._lock = threading.RLock()
        # Fast routing index: retain only the latest 50 experiences per
        # (workload, traffic condition, server), while keeping full history
        # for reporting and MySQL persistence.
        self._routing_history_limit = max(
            1, int(os.environ.get("AGENT_MEMORY_ROUTING_HISTORY_LIMIT", "50"))
        )
        from collections import defaultdict, deque
        self._routing_history = defaultdict(
            lambda: deque(maxlen=self._routing_history_limit)
        )
        self._condition_server_counts = {}
        self._write_queue = queue.Queue(
            maxsize=max(100, int(os.environ.get("AGENT_MEMORY_QUEUE_SIZE", "10000")))
        )
        self._pool = None
        self._initialize_database()
        self.load_experiences()
        # Database writes happen off the request thread.
        self._writer_thread = threading.Thread(
            target=self._database_writer,
            name="agent-memory-db-writer",
            daemon=True,
        )
        self._writer_thread.start()

    def _connect(self, with_database=True):
        import mysql.connector
        config = {
            "host": os.environ.get("MYSQL_HOST", "localhost"),
            "port": int(os.environ.get("MYSQL_PORT", "3306")),
            "user": os.environ.get("MYSQL_USER", "root"),
            "password": os.environ.get("MYSQL_PASSWORD", ""),
            "connection_timeout": int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "5")),
        }
        if with_database:
            config["database"] = os.environ.get("MYSQL_DATABASE", "cloud_load_balancer")
        return mysql.connector.connect(**config)

    def _initialize_database(self):
        """Create the database/table if permissions allow; fail clearly otherwise."""
        import mysql.connector
        database = os.environ.get("MYSQL_DATABASE", "cloud_load_balancer")
        if not re.fullmatch(r"[A-Za-z0-9_]+", database):
            raise ValueError("MYSQL_DATABASE may contain only letters, numbers and underscores.")
        try:
            connection = self._connect(with_database=False)
            try:
                cursor = connection.cursor()
                cursor.execute(
                    f"CREATE DATABASE IF NOT EXISTS `{database}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                connection.commit()
                cursor.close()
            finally:
                connection.close()

            self._pool = pooling.MySQLConnectionPool(
                pool_name="agent_memory_pool",
                pool_size=max(2, min(32, int(os.environ.get("MYSQL_POOL_SIZE", "32")))),
                pool_reset_session=True,
                host=os.environ.get("MYSQL_HOST", "localhost"),
                port=int(os.environ.get("MYSQL_PORT", "3306")),
                user=os.environ.get("MYSQL_USER", "root"),
                password=os.environ.get("MYSQL_PASSWORD", ""),
                database=database,
                connection_timeout=int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "5")),
                autocommit=False,
            )
            connection = self._pool.get_connection()
            try:
                cursor = connection.cursor()
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS agent_experiences (
                        id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
                        workload_type VARCHAR(100) NOT NULL,
                        traffic_state VARCHAR(100) NOT NULL,
                        selected_server VARCHAR(100) NOT NULL,
                        actual_latency_ms DOUBLE NOT NULL,
                        sla_limit_ms DOUBLE NULL,
                        sla_status VARCHAR(50) NOT NULL,
                        created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        INDEX idx_server (selected_server),
                        INDEX idx_condition (workload_type, traffic_state),
                        INDEX idx_created_at (created_at)
                    ) ENGINE=InnoDB
                """)
                connection.commit()
                cursor.close()
            finally:
                connection.close()
        except Exception as error:
            raise RuntimeError(
                "Agent Memory could not connect to MySQL or initialize its table. "
                "Check that MySQL Server is running and MYSQL_HOST, MYSQL_PORT, "
                "MYSQL_USER, MYSQL_PASSWORD and MYSQL_DATABASE are correct. "
                f"Underlying error: {error}"
            ) from error

    def _db_experience(self, row):
        return {
            "workload_type": row[0],
            "traffic_state": row[1],
            "selected_server": row[2],
            "actual_latency_ms": round(float(row[3]), 2),
            "sla_limit_ms": row[4],
            "sla_status": row[5],
        }

    def load_experiences(self):
        """Load MySQL history. Import legacy JSON once if the table is empty."""
        connection = self._pool.get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""SELECT workload_type, traffic_state, selected_server,
                              actual_latency_ms, sla_limit_ms, sla_status
                              FROM agent_experiences ORDER BY id""")
            rows = cursor.fetchall()
            cursor.close()
        finally:
            connection.close()

        if not rows and os.path.isfile(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as file:
                    legacy = json.load(file)
                if not isinstance(legacy, list) or not all(isinstance(x, dict) for x in legacy):
                    raise ValueError("Expected a JSON list of experience objects.")
                valid = []
                for item in legacy:
                    valid.append((
                        str(item["workload_type"]), str(item["traffic_state"]),
                        str(item["selected_server"]), float(item["actual_latency_ms"]),
                        item.get("sla_limit_ms"), str(item["sla_status"]),
                    ))
                if valid:
                    connection = self._pool.get_connection()
                    try:
                        cursor = connection.cursor()
                        cursor.executemany("""INSERT INTO agent_experiences
                            (workload_type, traffic_state, selected_server,
                             actual_latency_ms, sla_limit_ms, sla_status)
                            VALUES (%s, %s, %s, %s, %s, %s)""", valid)
                        connection.commit()
                        cursor.close()
                    except Exception:
                        connection.rollback()
                        raise
                    finally:
                        connection.close()
                    print(f"Imported {len(valid)} legacy experiences from {self.storage_path} into MySQL")
                    rows = valid
                    # Reload to maintain database ordering and normalized values.
                    connection = self._pool.get_connection()
                    try:
                        cursor = connection.cursor()
                        cursor.execute("""SELECT workload_type, traffic_state, selected_server,
                            actual_latency_ms, sla_limit_ms, sla_status
                            FROM agent_experiences ORDER BY id""")
                        rows = cursor.fetchall()
                        cursor.close()
                    finally:
                        connection.close()
            except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
                print(f"Warning: legacy Agent Memory was not imported: {error}")

        with self._lock:
            self.experiences = [self._db_experience(row) for row in rows]
            self._routing_history.clear()
            self._condition_server_counts.clear()
            for experience in self.experiences:
                self._index_experience_locked(experience)
        print(f"Loaded {len(self.experiences)} experiences from MySQL")

    def save_experiences(self):
        """Compatibility method; experiences are persisted when stored."""
        # Intentionally does not rewrite a full history file. MySQL writes happen
        # transactionally in store_experience().
        return None

    def _index_experience_locked(self, experience):
        """Update bounded routing history and cumulative observation counts."""
        key = (
            experience["workload_type"],
            experience["traffic_state"],
            experience["selected_server"],
        )
        self._routing_history[key].append(dict(experience))
        self._condition_server_counts[key] = self._condition_server_counts.get(key, 0) + 1

    def _insert_batch(self, experiences):
        """Persist a batch transactionally; raise if MySQL fails."""
        connection = self._pool.get_connection()
        try:
            cursor = connection.cursor()
            cursor.executemany(
                """INSERT INTO agent_experiences
                    (workload_type, traffic_state, selected_server,
                     actual_latency_ms, sla_limit_ms, sla_status)
                    VALUES (%s, %s, %s, %s, %s, %s)""",
                [(
                    item["workload_type"], item["traffic_state"],
                    item["selected_server"], item["actual_latency_ms"],
                    item["sla_limit_ms"], item["sla_status"],
                ) for item in experiences],
            )
            connection.commit()
            cursor.close()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _database_writer(self):
        """Batch queued experiences in a background thread and retry failures."""
        while True:
            first = self._write_queue.get()
            batch = [first]
            # Small batches reduce commit overhead without adding request latency.
            while len(batch) < 100:
                try:
                    batch.append(self._write_queue.get_nowait())
                except queue.Empty:
                    break

            retry_delay = 1.0
            while True:
                try:
                    self._insert_batch(batch)
                    break
                except Exception as error:
                    print(
                        f"Agent Memory background write failed; retrying "
                        f"{len(batch)} experience(s): {error}"
                    )
                    time.sleep(retry_delay)
                    retry_delay = min(retry_delay * 2, 30.0)

            for _ in batch:
                self._write_queue.task_done()

    def store_experience(self, workload_type, traffic_state, selected_server,
                         actual_latency_ms, sla_limit_ms, sla_status):
        """Update routing memory immediately and queue durable storage asynchronously."""
        experience = {
            "workload_type": workload_type,
            "traffic_state": traffic_state,
            "selected_server": selected_server,
            "actual_latency_ms": round(float(actual_latency_ms), 2),
            "sla_limit_ms": sla_limit_ms,
            "sla_status": sla_status,
        }

        # Make the experience available to routing immediately.
        with self._lock:
            self.experiences.append(experience)
            self._index_experience_locked(experience)

        try:
            self._write_queue.put_nowait(dict(experience))
        except queue.Full:
            # Preserve durability under extreme queue pressure. This uncommon
            # fallback may block, but avoids silently dropping an SLA record.
            self._insert_batch([experience])

    def get_server_condition_experiences(self, server_name, workload_type, traffic_state):
        """Return at most the latest configured number of relevant experiences."""
        key = (workload_type, traffic_state, server_name)
        with self._lock:
            return [dict(item) for item in self._routing_history.get(key, ())]

    def get_server_condition_experience_count(self, server_name, workload_type, traffic_state):
        """Return the cumulative count without scanning full history."""
        key = (workload_type, traffic_state, server_name)
        with self._lock:
            return self._condition_server_counts.get(key, 0)

    # ========================================================
    # GET ALL EXPERIENCES
    # ========================================================

    def get_all_experiences(self):
        with self._lock:
            return [dict(item) for item in self.experiences]


    # ========================================================
    # GET EXPERIENCES FOR A SERVER
    # ========================================================

    def get_server_experiences(
        self,
        server_name
    ):

        with self._lock:
            return [
                dict(experience)
                for experience in self.experiences
                if experience["selected_server"] == server_name
            ]


        # ========================================================
    # GET EXPERIENCES FOR WORKLOAD AND TRAFFIC CONDITION
    # ========================================================

    def get_condition_experiences(
        self,
        workload_type,
        traffic_state
    ):

        with self._lock:
            return [
                dict(experience)
                for experience in self.experiences
                if experience["workload_type"] == workload_type
                and experience["traffic_state"] == traffic_state
            ]


    # ========================================================
    # GET SERVER STATISTICS
    # ========================================================

    def get_server_statistics(
        self,
        server_name
    ):

        experiences = (
            self.get_server_experiences(
                server_name
            )
        )


        total_requests = len(
            experiences
        )


        if total_requests == 0:

            return {

                "server":
                    server_name,

                "total_requests":
                    0,

                "sla_met":
                    0,

                "sla_violated":
                    0,

                "compliance_percentage":
                    0.0,

                "average_latency_ms":
                    0.0
            }


        sla_met = sum(

            1

            for experience in experiences

            if experience["sla_status"]
            == "SLA_MET"
        )


        sla_violated = sum(

            1

            for experience in experiences

            if experience["sla_status"]
            == "SLA_VIOLATED"
        )


        total_latency = sum(

            experience[
                "actual_latency_ms"
            ]

            for experience in experiences
        )


        compliance_percentage = (

            sla_met
            / total_requests

        ) * 100


        average_latency = (

            total_latency
            / total_requests
        )


        return {

            "server":
                server_name,

            "total_requests":
                total_requests,

            "sla_met":
                sla_met,

            "sla_violated":
                sla_violated,

            "compliance_percentage":
                round(
                    compliance_percentage,
                    2
                ),

            "average_latency_ms":
                round(
                    average_latency,
                    2
                )
        }


    # ========================================================
    # GET ALL SERVER STATISTICS
    # ========================================================

    def get_all_server_statistics(
        self
    ):

        servers = [

            "Server 1",
            "Server 2",
            "Server 3"
        ]


        statistics = {}


        for server in servers:

            statistics[server] = (
                self.get_server_statistics(
                    server
                )
            )


        return statistics


    # ========================================================
    # MEMORY SIZE
    # ========================================================

    def get_memory_size(self):
        with self._lock:
            return len(self.experiences)


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    memory = AgentMemory()


    # --------------------------------------------------------
    # Store sample experiences
    # --------------------------------------------------------

    memory.store_experience(

        workload_type="HEAVY_COMPUTE",

        traffic_state="HIGH_VOLUME",

        selected_server="Server 1",

        actual_latency_ms=620,

        sla_limit_ms=500,

        sla_status="SLA_VIOLATED"
    )


    memory.store_experience(

        workload_type="LIGHT_COMPUTE",

        traffic_state="NORMAL",

        selected_server="Server 1",

        actual_latency_ms=300,

        sla_limit_ms=500,

        sla_status="SLA_MET"
    )


    memory.store_experience(

        workload_type="MEDIUM_LOGIC",

        traffic_state="NORMAL",

        selected_server="Server 2",

        actual_latency_ms=400,

        sla_limit_ms=500,

        sla_status="SLA_MET"
    )


    memory.store_experience(

        workload_type="HEAVY_COMPUTE",

        traffic_state="HIGH_VOLUME",

        selected_server="Server 2",

        actual_latency_ms=700,

        sla_limit_ms=500,

        sla_status="SLA_VIOLATED"
    )


    # --------------------------------------------------------
    # Display experiences
    # --------------------------------------------------------

    print("Stored Experiences:")

    for experience in (
        memory.get_all_experiences()
    ):

        print(experience)


    # --------------------------------------------------------
    # Memory size
    # --------------------------------------------------------

    print(
        "\nTotal Experiences:",
        memory.get_memory_size()
    )


    # --------------------------------------------------------
    # Server statistics
    # --------------------------------------------------------

    print(
        "\nServer Statistics:"
    )


    all_statistics = (
        memory.get_all_server_statistics()
    )


    for server, statistics in (
        all_statistics.items()
    ):

        print(
            server,
            "->",
            statistics
        )