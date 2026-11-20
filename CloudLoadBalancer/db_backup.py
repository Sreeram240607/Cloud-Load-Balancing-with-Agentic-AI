"""
Backup / restore for Agent Memory (MySQL table `agent_experiences`).

Usage
-----
    python db_backup.py backup            create a compressed backup now
    python db_backup.py list              show available backups
    python db_backup.py status            show DB row count and latest backup
    python db_backup.py verify <file>     check a backup file is intact
    python db_backup.py restore <file>            restore (refuses if table has data)
    python db_backup.py restore <file> --replace  restore and replace current data

Settings come from the same environment variables as the load balancer:
MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE.
Extra settings:
    BACKUP_DIR   where backups are stored      (default /app/data/db_backups)
    BACKUP_KEEP  how many backups to keep      (default 100)
"""

import gzip
import hashlib
import json
import os
import re
import sys
import time

import mysql.connector


BACKUP_DIR = os.environ.get("BACKUP_DIR", "/app/data/db_backups")
BACKUP_KEEP = int(os.environ.get("BACKUP_KEEP", "100"))

TABLE = "agent_experiences"
RESTORE_TABLE = "agent_experiences_restore"
OLD_TABLE = "agent_experiences_old"

COLUMNS = [
    "id",
    "workload_type",
    "traffic_state",
    "selected_server",
    "actual_latency_ms",
    "sla_limit_ms",
    "sla_status",
    "created_at",
]

# Same definition as agent_memory.py, so a restore can rebuild the table
# even on a completely empty database.
CREATE_TABLE_SQL = """
CREATE TABLE {name} (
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
"""


# ============================================================
# DATABASE CONNECTION
# ============================================================

def _database_name():
    database = os.environ.get("MYSQL_DATABASE", "cloud_load_balancer")
    if not re.fullmatch(r"[A-Za-z0-9_]+", database):
        raise ValueError("MYSQL_DATABASE may contain only letters, numbers and underscores.")
    return database


def connect(with_database=True):
    config = {
        "host": os.environ.get("MYSQL_HOST", "localhost"),
        "port": int(os.environ.get("MYSQL_PORT", "3306")),
        "user": os.environ.get("MYSQL_USER", "root"),
        "password": os.environ.get("MYSQL_PASSWORD", ""),
        "connection_timeout": int(os.environ.get("MYSQL_CONNECT_TIMEOUT", "10")),
    }
    if with_database:
        config["database"] = _database_name()
    return mysql.connector.connect(**config)


def _table_exists(cursor, name):
    cursor.execute("SHOW TABLES LIKE %s", (name,))
    return cursor.fetchone() is not None


def count_rows():
    """Number of rows in the live table (0 if the table does not exist)."""
    try:
        connection = connect()
    except mysql.connector.Error as error:
        if getattr(error, "errno", None) == 1049:   # unknown database
            return 0
        raise
    try:
        cursor = connection.cursor()
        if not _table_exists(cursor, TABLE):
            return 0
        cursor.execute(f"SELECT COUNT(*) FROM {TABLE}")
        return cursor.fetchone()[0]
    finally:
        connection.close()


# ============================================================
# FILE HELPERS
# ============================================================

def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _meta_path(backup_path):
    return backup_path + ".meta.json"


def _backup_files():
    if not os.path.isdir(BACKUP_DIR):
        return []
    return sorted(
        os.path.join(BACKUP_DIR, name)
        for name in os.listdir(BACKUP_DIR)
        if name.endswith(".jsonl.gz")
    )


def _prune():
    """Keep only the newest BACKUP_KEEP backups."""
    files = _backup_files()
    for old in files[:-BACKUP_KEEP] if BACKUP_KEEP > 0 else []:
        for path in (old, _meta_path(old)):
            try:
                os.remove(path)
            except OSError:
                pass


# ============================================================
# BACKUP
# ============================================================

def create_backup():
    """Write a compressed, checksummed snapshot of the table.

    Returns the backup path, or None if the table is empty. An empty table
    is never backed up, because rotation could otherwise push every good
    backup out after the database is wiped by mistake.
    """
    os.makedirs(BACKUP_DIR, exist_ok=True)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    final_path = os.path.join(BACKUP_DIR, f"{TABLE}_{stamp}.jsonl.gz")
    temp_path = final_path + ".tmp"

    rows_written = 0
    connection = connect()

    try:
        cursor = connection.cursor()

        # One consistent snapshot, even while the load balancer keeps writing.
        cursor.execute(f"SELECT {', '.join(COLUMNS)} FROM {TABLE} ORDER BY id")

        with gzip.open(temp_path, "wt", encoding="utf-8") as file:
            while True:
                batch = cursor.fetchmany(5000)
                if not batch:
                    break
                for row in batch:
                    record = {}
                    for column, value in zip(COLUMNS, row):
                        if hasattr(value, "strftime"):
                            value = value.strftime("%Y-%m-%d %H:%M:%S")
                        record[column] = value
                    file.write(json.dumps(record) + "\n")
                    rows_written += 1

        cursor.close()

    finally:
        connection.close()

    if rows_written == 0:
        os.remove(temp_path)
        print("Backup skipped: the table is empty.")
        return None

    checksum = _sha256(temp_path)
    os.replace(temp_path, final_path)

    meta = {
        "file": os.path.basename(final_path),
        "table": TABLE,
        "rows": rows_written,
        "sha256": checksum,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    with open(_meta_path(final_path), "w", encoding="utf-8") as file:
        json.dump(meta, file)

    _prune()

    print(f"Backup created: {final_path} ({rows_written} rows)")
    return final_path


# ============================================================
# VERIFY
# ============================================================

def verify_backup(path):
    """Return (ok, message). Checks checksum and row count."""
    if not os.path.isfile(path):
        return False, f"File not found: {path}"

    try:
        with open(_meta_path(path), "r", encoding="utf-8") as file:
            meta = json.load(file)
    except (OSError, ValueError):
        return False, "Metadata file is missing or unreadable."

    if _sha256(path) != meta.get("sha256"):
        return False, "Checksum mismatch: the backup file is corrupted."

    try:
        with gzip.open(path, "rt", encoding="utf-8") as file:
            rows = sum(1 for _ in file)
    except (OSError, EOFError) as error:
        return False, f"Backup cannot be read: {error}"

    if rows != meta.get("rows"):
        return False, f"Row count mismatch: expected {meta.get('rows')}, found {rows}."

    return True, f"OK: {rows} rows, checksum matches."


# ============================================================
# RESTORE
# ============================================================

def restore_backup(path, replace=False):
    """Restore a backup. Builds a new table first and swaps it in atomically,
    so a failure part-way never leaves the live table half-restored."""

    ok, message = verify_backup(path)
    if not ok:
        raise RuntimeError(f"Refusing to restore: {message}")

    existing_rows = count_rows()
    if existing_rows > 0 and not replace:
        raise RuntimeError(
            f"The table already has {existing_rows} rows. "
            "Use --replace to overwrite them."
        )

    # Make sure the database exists (needed after a total loss).
    admin = connect(with_database=False)
    try:
        cursor = admin.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{_database_name()}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        admin.commit()
    finally:
        admin.close()

    connection = connect()
    inserted = 0

    try:
        cursor = connection.cursor()

        cursor.execute(f"DROP TABLE IF EXISTS {RESTORE_TABLE}")
        cursor.execute(CREATE_TABLE_SQL.format(name=RESTORE_TABLE))

        insert_sql = (
            f"INSERT INTO {RESTORE_TABLE} ({', '.join(COLUMNS)}) "
            f"VALUES ({', '.join(['%s'] * len(COLUMNS))})"
        )

        batch = []

        with gzip.open(path, "rt", encoding="utf-8") as file:
            for line in file:
                record = json.loads(line)
                batch.append(tuple(record[column] for column in COLUMNS))
                if len(batch) >= 1000:
                    cursor.executemany(insert_sql, batch)
                    connection.commit()
                    inserted += len(batch)
                    batch = []

        if batch:
            cursor.executemany(insert_sql, batch)
            connection.commit()
            inserted += len(batch)

        # Swap the restored table in.
        if _table_exists(cursor, TABLE):
            cursor.execute(
                f"RENAME TABLE {TABLE} TO {OLD_TABLE}, "
                f"{RESTORE_TABLE} TO {TABLE}"
            )
            cursor.execute(f"DROP TABLE {OLD_TABLE}")
        else:
            cursor.execute(f"RENAME TABLE {RESTORE_TABLE} TO {TABLE}")

        connection.commit()

    except Exception:
        try:
            cursor.execute(f"DROP TABLE IF EXISTS {RESTORE_TABLE}")
            connection.commit()
        except Exception:
            pass
        raise

    finally:
        connection.close()

    print(f"Restore complete: {inserted} rows restored from {os.path.basename(path)}")
    print("Restart the load balancer so it reloads the restored memory:")
    print("    kubectl rollout restart deployment/load-balancer")
    return inserted


# ============================================================
# COMMAND LINE
# ============================================================

def _cmd_list():
    files = _backup_files()
    if not files:
        print(f"No backups in {BACKUP_DIR}")
        return 0
    for path in files:
        try:
            with open(_meta_path(path), "r", encoding="utf-8") as file:
                meta = json.load(file)
            rows = meta.get("rows")
        except (OSError, ValueError):
            rows = "?"
        size_kb = os.path.getsize(path) / 1024
        print(f"{os.path.basename(path)}  rows={rows}  size={size_kb:.1f} KB")
    print(f"Total: {len(files)} backups")
    return 0


def _cmd_status():
    print(f"Rows in database table: {count_rows()}")
    files = _backup_files()
    if not files:
        print("Latest backup: none")
        return 1
    latest = files[-1]
    age_min = (time.time() - os.path.getmtime(latest)) / 60
    ok, message = verify_backup(latest)
    print(f"Latest backup: {os.path.basename(latest)} ({age_min:.1f} minutes old)")
    print(f"Latest backup check: {message}")
    return 0 if ok else 1


def main(argv):
    command = argv[1] if len(argv) > 1 else ""

    if command == "backup":
        return 0 if create_backup() else 2

    if command == "list":
        return _cmd_list()

    if command == "status":
        return _cmd_status()

    if command == "verify" and len(argv) > 2:
        ok, message = verify_backup(argv[2])
        print(message)
        return 0 if ok else 1

    if command == "restore" and len(argv) > 2:
        try:
            restore_backup(argv[2], replace="--replace" in argv)
            return 0
        except RuntimeError as error:
            print(f"ERROR: {error}")
            return 1

    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
