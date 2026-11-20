
import json
import os
import shutil
from datetime import datetime
from pathlib import Path


class BackupManager:
    def __init__(
        self,
        memory_path="agent_memory.json",
        backup_dir="backups"
    ):
        self.memory_path = Path(memory_path)
        self.backup_dir = Path(backup_dir)

        self.backup_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def create_backup(self):
        """Create a timestamped backup of Agent Memory."""

        if not self.memory_path.exists():
            raise FileNotFoundError(
                f"Agent Memory file not found: {self.memory_path}"
            )

        # Verify that the source contains valid JSON.
        with self.memory_path.open("r", encoding="utf-8") as file:
            memory_data = json.load(file)

        if not isinstance(memory_data, list):
            raise ValueError(
                "Agent Memory must contain a JSON list."
            )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

        backup_path = (
            self.backup_dir
            / f"agent_memory_{timestamp}.json"
        )

        # Write valid JSON to a temporary file first.
        temporary_path = backup_path.with_suffix(".tmp")

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(
                    memory_data,
                    file,
                    indent=4
                )
                file.flush()
                os.fsync(file.fileno())

            # Verify the backup before finalizing it.
            with temporary_path.open(
                "r",
                encoding="utf-8"
            ) as file:
                verified_data = json.load(file)

            if verified_data != memory_data:
                raise ValueError(
                    "Backup verification failed."
                )

            os.replace(temporary_path, backup_path)

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

        print("BACKUP CREATED SUCCESSFULLY")
        print(f"Backup file: {backup_path}")
        print(f"Experiences backed up: {len(memory_data)}")

        return str(backup_path)

    def list_backups(self):
        """List available Agent Memory backups."""

        backups = sorted(
            self.backup_dir.glob("agent_memory_*.json")
        )

        if not backups:
            print("No backups found.")
            return []

        print("AVAILABLE BACKUPS")

        for backup in backups:
            print(backup.name)

        return backups

    
    def restore_backup(self, backup_path):
        """Restore Agent Memory from a selected backup."""

        backup_path = Path(backup_path)

        if not backup_path.is_file():
            raise FileNotFoundError(
                f"Backup file not found: {backup_path}"
            )

        # Validate the backup before changing Agent Memory.
        with backup_path.open("r", encoding="utf-8") as file:
            backup_data = json.load(file)

        if not isinstance(backup_data, list):
            raise ValueError(
                "Backup must contain a JSON list."
            )

        self.memory_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        temporary_path = self.memory_path.with_suffix(".restore.tmp")

        try:
            with temporary_path.open(
                "w",
                encoding="utf-8"
            ) as file:
                json.dump(backup_data, file, indent=4)
                file.flush()
                os.fsync(file.fileno())

            # Verify the temporary file before replacing memory.
            with temporary_path.open(
                "r",
                encoding="utf-8"
            ) as file:
                verified_data = json.load(file)

            if verified_data != backup_data:
                raise ValueError(
                    "Restored data verification failed."
                )

            os.replace(temporary_path, self.memory_path)

        finally:
            if temporary_path.exists():
                temporary_path.unlink()

        print("AGENT MEMORY RESTORED SUCCESSFULLY")
        print(f"Source backup: {backup_path}")
        print(f"Experiences restored: {len(backup_data)}")



if __name__ == "__main__":
    manager = BackupManager(
        memory_path="agent_memory.json",
        backup_dir="backups"
    )

    manager.create_backup()
    manager.list_backups()
