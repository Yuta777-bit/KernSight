"""Import local remediation review records. No scanner integration."""

import csv
import hashlib
import json
from itertools import islice

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .logger import now
from .scope import Policy


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_max_length=2048, str_strip_whitespace=True
    )
    host: str
    check: str = Field(min_length=1, max_length=160)
    severity: str = "Unspecified"
    title: str = ""
    timestamp: str = ""
    screenshot: str = ""


def rows(stream, fmt):
    if fmt == "csv":
        reader = csv.DictReader(stream, strict=True)
        fields = reader.fieldnames or []
        if not {"host", "check"}.issubset(fields) or len(fields) != len(set(fields)):
            raise ValueError("CSV needs unique headers including host and check")
        yield from reader
    elif fmt == "json":
        data = json.load(stream)
        yield from data if isinstance(data, list) else [data]
    else:
        for line in stream:
            if fmt == "txt":
                yield {"host": line.strip(), "check": "Manual review"}
            else:
                try:
                    yield json.loads(line)
                except (ValueError, RecursionError):
                    yield None


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def process(
    store,
    p,
    path,
    preview=True,
    complete=False,
    resume=None,
    cancel=lambda: False,
    progress=lambda n: None,
    expected=None,
):
    fmt = path.suffix.lower()[1:]
    if fmt not in store.cfg.application.import_formats:
        raise ValueError("Unsupported or disabled file format")
    if not path.is_file() or path.stat().st_size > (
        16000000 if fmt == "json" else 128000000
    ):
        raise ValueError("Expected a regular local file within the import limit")
    signature = digest(path)
    scope = store.project(p, True)["scope"]
    policy = Policy.parse(scope)
    if expected and expected != (signature, scope):
        raise ValueError("File or scope changed. Preview again.")
    run = resume
    count = bad = 0
    reasons = {}
    sample = []
    seen = set()
    duplicates = 0
    if run:
        old = store.one(
            "SELECT * FROM runs WHERE project=? AND id=? AND state!='Done'", p, run
        )
        if (signature, scope, path.name) != (
            old["digest"],
            old["policy"],
            old["source"],
        ):
            raise ValueError("File or scope changed. Start a fresh import.")
        count, bad = old["checkpoint"], old["rejected"]
        seen.update(
            row[0]
            for row in store.db.execute(
                "SELECT key FROM observations WHERE project=? AND run=?", (p, run)
            )
        )
    elif not preview:
        with store.db:
            run = store.db.execute(
                "INSERT INTO runs(project,source,digest,policy,started,state,complete) VALUES(?,?,?,?,?,'Pending',?)",
                (p, path.name, signature, scope, now(), complete),
            ).lastrowid
            store.audit(p, "Started", run)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        it = islice(rows(stream, fmt), count, None)
        while not cancel():
            batch = list(islice(it, 500))
            if not batch:
                break
            accepted = []
            denied = []
            for raw in batch:
                count += 1
                try:
                    record = Record.model_validate(raw)
                    decision = policy.decide(record.host)
                    reason = None if decision.allowed else decision.reason
                except ValidationError:
                    reason = "Invalid review record"
                if reason:
                    bad += 1
                    reasons[reason] = reasons.get(reason, 0) + 1
                    denied.append(reason)
                    continue
                record.host = decision.host
                key = json.dumps([record.host, record.check])
                if key in seen:
                    duplicates += 1
                    continue
                seen.add(key)
                accepted.append((p, run, key, record.model_dump_json()))
                if len(sample) < 3:
                    sample.append(record.title or record.check)
            if not preview:
                with store.db:
                    if (
                        store.db.execute(
                            "UPDATE runs SET checkpoint=?,rejected=? WHERE id=? AND checkpoint=? AND state='Pending'",
                            (count, bad, run, count - len(batch)),
                        ).rowcount
                        != 1
                    ):
                        raise ValueError("Run changed by another session")
                    if store.project(p, True)["scope"] != scope:
                        raise ValueError("Scope changed")
                    store.db.executemany(
                        "INSERT OR IGNORE INTO observations VALUES(?,?,?,?)", accepted
                    )
                    for reason in set(denied):
                        store.audit(
                            p, "Rejected " + str(denied.count(reason)), run, reason
                        )
            progress(count)
        else:
            return {"run": run, "paused": True, "processed": count}
    if digest(path) != signature:
        raise ValueError("File changed during processing")
    if not preview:
        with store.db:
            if store.project(p, True)["scope"] != scope:
                raise ValueError("Scope changed")
            store.db.execute(
                "UPDATE runs SET state='Done',complete=complete AND rejected=0 WHERE id=?",
                (run,),
            )
            store.audit(p, "Completed", run)
    return {
        "run": run,
        "processed": count,
        "rejected": bad,
        "reasons": reasons,
        "sample": sample,
        "unique": len(seen),
        "duplicates_skipped_first_record_kept": duplicates,
        "token": (signature, scope),
    }


def compare(store, p, first, second):
    def snapshot(n):
        r = store.one(
            "SELECT * FROM runs WHERE project=? AND id=? AND state='Done'", p, n
        )
        data = dict(
            store.db.execute(
                "SELECT key,payload FROM observations WHERE project=? AND run=?", (p, n)
            )
        )
        return r, data

    a, left = snapshot(first)
    b, right = snapshot(second)
    if first >= second or a["policy"] != b["policy"]:
        raise ValueError("Select chronological runs with identical policy")
    return {
        "added": sorted(right.keys() - left.keys()),
        "changed": sorted(k for k in left.keys() & right.keys() if left[k] != right[k]),
        "absent": sorted(left.keys() - right.keys()) if b["complete"] else [],
    }
