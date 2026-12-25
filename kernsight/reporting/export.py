import csv
import html
import io
import json
import re
import textwrap
from pathlib import Path


def finding(name, row):
    return {
        "Project": name,
        "Affected host": row["host"],
        "Check": row["check"],
        "Title": row["title"],
        "Reported severity": row["severity"],
        "Timestamp": row["timestamp"] or row["started"],
        "Source": row["source"],
        "Screenshot reference": ", ".join(
            filter(None, [row["screenshot"], row.get("attachments")])
        ),
        "Verification": row["state"],
        "Steps to reproduce": "",
        "Impact": "",
        "Remediation": "",
        "Manual notes": row["notes"],
    }


def safe_cell(x):
    s = str(x)
    return (
        "'" + s
        if s.lstrip().startswith(("=", "+", "-", "@"))
        or s.startswith(("\t", "\r", "\n"))
        else s
    )


def export(path: Path, items):
    if not items:
        raise ValueError("Nothing to export")
    ext = path.suffix.lower()
    if ext == ".json":
        data = json.dumps(items, indent=2, ensure_ascii=False).encode()
    elif ext == ".csv":
        output = io.StringIO(newline="")
        writer = csv.writer(output)
        writer.writerow(items[0].keys())
        for item in items:
            writer.writerow([safe_cell(v) for v in item.values()])
        data = output.getvalue().encode("utf-8-sig")
    elif ext == ".md":

        def escape(v):
            return (
                re.sub(r"([\\\x60*_{}\[\]()#+.!|~-])", r"\\\1", html.escape(str(v)))
                .replace("\r", " ")
                .replace("\n", " ")
            )

        data = "\n\n---\n\n".join(
            "\n\n".join(f"**{escape(k)}**  \n{escape(v)}" for k, v in r.items())
            for r in items
        ).encode()
    elif ext == ".pdf":
        from reportlab.pdfgen.canvas import Canvas

        buf = io.BytesIO()
        pdf = Canvas(buf, pagesize=(595, 842))
        for item in items:
            y = 800
            for k, v in item.items():
                for line in textwrap.wrap(f"{k}: {v}", 80):
                    if y < 50:
                        pdf.showPage()
                        y = 800
                    pdf.setFont("Courier", 10)
                    pdf.drawString(40, y, line)
                    y -= 15
                y -= 8
            pdf.showPage()
        pdf.save()
        data = buf.getvalue()
    else:
        raise ValueError("Use .json, .csv, .md or .pdf")
    with path.open("xb") as f:
        f.write(data)
