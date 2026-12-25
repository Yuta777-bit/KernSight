"""Consistent local database snapshots. Restore to a new workspace only."""

import sqlite3

from .database import SCHEMA, Store, initialize


def backup(store, path, project=None):
    with path.open("xb"):
        pass
    dest = sqlite3.connect(path)
    try:
        if project is None:
            store.db.backup(dest)
        else:
            store.project(project)
            dest.execute("PRAGMA foreign_keys=ON")
            dest.executescript(SCHEMA)
            with store.db, dest:
                store.db.execute("BEGIN")
                for table in (
                    "projects",
                    "runs",
                    "observations",
                    "reviews",
                    "attachments",
                    "audit",
                ):
                    column = "id" if table == "projects" else "project"
                    rows = store.db.execute(
                        f"SELECT * FROM {table} WHERE {column}=?", (project,)
                    )
                    marks = ",".join("?" for _ in rows.description)
                    dest.executemany(f"INSERT INTO {table} VALUES({marks})", rows)
        if dest.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("Snapshot integrity check failed")
    finally:
        dest.close()


def restore(path, root):
    if root.exists():
        raise ValueError("Choose a new workspace directory")
    src = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        src.execute("PRAGMA trusted_schema=OFF")
        if (
            src.execute("PRAGMA integrity_check").fetchone()[0] != "ok"
            or src.execute("PRAGMA user_version").fetchone()[0] != 1
        ):
            raise ValueError("Invalid snapshot")
        root.mkdir(parents=True)
        initialize(root)
        dest = Store(root)
        try:
            schema = "SELECT type,name,sql FROM sqlite_master ORDER BY type,name"
            if (
                list(src.execute(schema)) != [tuple(r) for r in dest.db.execute(schema)]
                or src.execute("PRAGMA foreign_key_check").fetchone()
            ):
                raise ValueError("Incompatible or inconsistent snapshot")
            src.backup(dest.db)
        finally:
            dest.close()
    finally:
        src.close()
