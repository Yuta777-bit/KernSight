import json
import os
import platform
import shutil
import sqlite3
from pathlib import Path

from ..version import __version__
from .config import load_config, resolve_local
from .logger import event, now, setup
from .scope import Policy

SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE projects(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE COLLATE NOCASE NOT NULL,scope TEXT NOT NULL,archived INTEGER DEFAULT 0);
CREATE TABLE runs(id INTEGER PRIMARY KEY,project INTEGER REFERENCES projects ON DELETE CASCADE,source TEXT,digest TEXT,policy TEXT,started TEXT,state TEXT,checkpoint INTEGER DEFAULT 0,rejected INTEGER DEFAULT 0,complete INTEGER,UNIQUE(project,id));
CREATE TABLE observations(project INTEGER,run INTEGER,key TEXT,payload TEXT,PRIMARY KEY(run,key),FOREIGN KEY(project,run) REFERENCES runs(project,id) ON DELETE CASCADE);
CREATE TABLE reviews(project INTEGER REFERENCES projects ON DELETE CASCADE,key TEXT,state TEXT,notes TEXT,run INTEGER,PRIMARY KEY(project,key,run),FOREIGN KEY(run,key) REFERENCES observations(run,key) ON DELETE CASCADE);
CREATE TABLE attachments(project INTEGER REFERENCES projects ON DELETE CASCADE,run INTEGER,key TEXT,name TEXT UNIQUE,FOREIGN KEY(run,key) REFERENCES observations(run,key) ON DELETE CASCADE);
CREATE TABLE audit(id INTEGER PRIMARY KEY,project INTEGER REFERENCES projects ON DELETE CASCADE,stamp TEXT,action TEXT,run INTEGER,reason TEXT);
CREATE INDEX history ON audit(project,id);
CREATE INDEX snapshots ON observations(project,key,run);
PRAGMA user_version=1;
COMMIT;
"""
STATES = [
    "Unverified",
    "Under review",
    "Manually verified",
    "False positive",
    "Archived",
]


def home():
    return Path(os.getenv("KERNSIGHT_HOME", Path.home() / ".kernsight")).resolve()


def initialize(root):
    root.mkdir(parents=True, exist_ok=True)
    for name in ("scope.txt", "config.yaml"):
        path = root / name
        if not path.exists():
            with path.open("xb") as out:
                out.write((Path(__file__).parents[1] / "resources" / name).read_bytes())


class Store:
    def __init__(self, root=None):
        self.root = (root or home()).resolve()
        self.cfg = load_config(self.root / "config.yaml")
        self.path = resolve_local(self.root, self.cfg.paths.database)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.log = setup(self.root, self.cfg.application.logging_level)
        self.db = sqlite3.connect(self.path, timeout=5)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA trusted_schema=OFF")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            if self.db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                raise ValueError("Existing database is not a KernSight workspace")
            self.db.executescript(SCHEMA)
        elif version != 1:
            raise ValueError("Unsupported database version")

    def close(self):
        self.db.close()
        for h in self.log.handlers:
            h.close()

    def rows(self, sql, *args):
        return [dict(r) for r in self.db.execute(sql, args)]

    def one(self, sql, *args):
        row = self.db.execute(sql, args).fetchone()
        if row is None:
            raise ValueError("Record unavailable in this project")
        return dict(row)

    def audit(self, p, action, run=None, reason=None):
        self.db.execute(
            "INSERT INTO audit(project,stamp,action,run,reason) VALUES(?,?,?,?,?)",
            (p, now(), action, run, reason),
        )
        event(self.log, action, p, run, reason)

    def project(self, p, edit=False):
        row = self.one("SELECT * FROM projects WHERE id=?", p)
        if edit and row["archived"]:
            raise ValueError("Restore this project before editing")
        return row

    def create(self, name, scope=None):
        if scope is None:
            scope = resolve_local(self.root, self.cfg.paths.scope).read_text(
                encoding="utf-8-sig"
            )
        Policy.parse(scope)
        if not name.strip() or not name.isprintable():
            raise ValueError("Enter a valid project name")
        with self.db:
            p = self.db.execute(
                "INSERT INTO projects(name,scope) VALUES(?,?)", (name.strip(), scope)
            ).lastrowid
            self.audit(p, "Created")
        return p

    def change(self, p, field, value):
        if field not in ("name", "scope", "archived"):
            raise ValueError("Invalid field")
        self.project(p, field != "archived")
        if field == "scope":
            Policy.parse(value)
        if field == "name" and (not value.strip() or not value.isprintable()):
            raise ValueError("Invalid name")
        with self.db:
            self.db.execute(f"UPDATE projects SET {field}=? WHERE id=?", (value, p))
            self.audit(p, "Updated " + field)

    def delete(self, p, confirmation):
        with self.db:
            if (
                self.db.execute(
                    "DELETE FROM projects WHERE id=? AND name=? COLLATE BINARY",
                    (p, confirmation),
                ).rowcount
                != 1
            ):
                raise ValueError("Type the exact project name")
            event(self.log, "Deleted", p)

    def review(self, p, key, state, notes):
        self.project(p, True)
        if state not in STATES:
            raise ValueError("Invalid verification state")
        run = self.one(
            "SELECT run FROM observations o JOIN runs r ON r.id=o.run WHERE o.project=? AND o.key=? AND r.state='Done' ORDER BY run DESC LIMIT 1",
            p,
            key,
        )["run"]
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO reviews VALUES(?,?,?,?,?)",
                (p, key, state, notes, run),
            )
            self.audit(p, "Review updated")

    def records(self, p, query="", limit=50, offset=0, state="", severity=""):
        rows = self.rows(
            """SELECT (SELECT group_concat(name) FROM attachments t WHERE t.run=o.run AND t.key=o.key) attachments,o.run,o.key,o.payload,r.source,r.started,coalesce(v.state,'Unverified') state,coalesce(v.notes,'') notes
  FROM observations o JOIN runs r ON r.id=o.run LEFT JOIN reviews v ON v.project=o.project AND v.key=o.key AND v.run=o.run
  WHERE o.project=? AND r.state='Done' AND o.run=(SELECT max(b.run) FROM observations b JOIN runs a ON a.id=b.run WHERE b.project=o.project AND b.key=o.key AND a.state='Done')
  AND (?='' OR coalesce(v.state,'Unverified')=?) AND (?='' OR json_extract(o.payload,'$.severity')=?) AND (o.payload LIKE ? OR v.state LIKE ? OR v.notes LIKE ?) ORDER BY o.key LIMIT ? OFFSET ?""",
            p,
            state,
            state,
            severity,
            severity,
            *(["%" + query + "%"] * 3),
            limit,
            offset,
        )
        return [dict(**json.loads(r.pop("payload")), **r) for r in rows]

    def summary(self, p):
        return self.rows(
            """SELECT coalesce(v.state,'Unverified') verification,json_extract(o.payload,'$.severity') severity,count(*) total
   FROM observations o JOIN runs r ON r.id=o.run LEFT JOIN reviews v ON v.run=o.run AND v.key=o.key
   WHERE o.project=? AND r.state='Done' AND o.run=(SELECT max(b.run) FROM observations b JOIN runs a ON a.id=b.run WHERE b.project=o.project AND b.key=o.key AND a.state='Done')
   GROUP BY verification,severity""",
            p,
        )

    def doctor(self):
        import psutil

        return {
            "version": __version__,
            "system": platform.system(),
            "cpu": platform.machine(),
            "memory_mb": psutil.Process().memory_info().rss // 1048576,
            "free_mb": shutil.disk_usage(self.root).free // 1048576,
            "integrity": self.db.execute("PRAGMA quick_check").fetchone()[0],
            "config": "valid",
            "projects": self.db.execute("SELECT count(*) FROM projects").fetchone()[0],
            "unfinished": self.db.execute(
                "SELECT count(*) FROM runs WHERE state!='Done'"
            ).fetchone()[0],
        }
