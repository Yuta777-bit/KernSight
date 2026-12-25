import json
from pathlib import Path

from PySide6.QtCore import QPropertyAnimation, Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.backup import backup, restore
from ..core.config import load_config, resolve_local
from ..core.database import STATES
from ..core.pipeline import compare, process
from ..core.scope import Policy
from ..reporting.export import export, finding
from .workers import Job


def label(text, style=""):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(text)
    w.setObjectName(style)
    w.setWordWrap(True)
    return w


def button(layout, text, fn, primary=False):
    w = QPushButton(text)
    if primary:
        w.setObjectName("primary")
    w.clicked.connect(lambda: fn())
    layout.addWidget(w)
    return w


def row(layout):
    bar = QHBoxLayout()
    layout.addLayout(bar)
    return bar


def ask(parent, title, default=""):
    value, ok = QInputDialog.getText(parent, "KernSight", title, text=default)
    return value.strip() if ok else ""


def file(parent, save=False):
    name = (QFileDialog.getSaveFileName if save else QFileDialog.getOpenFileName)(
        parent
    )[0]
    if name:
        if name.startswith(("//", r"\\")):
            raise ValueError("Choose a local file")
        return Path(name)


class Window(QMainWindow):
    def __init__(self, store):
        super().__init__()
        self.s = store
        self.job = None
        self.resize(1190, 790)
        self.setWindowTitle("K E R N S I G H T   /   Offline review")
        central = QWidget()
        self.setCentralWidget(central)
        base = QHBoxLayout(central)
        base.setContentsMargins(20, 20, 20, 20)
        base.setSpacing(24)
        side = QVBoxLayout()
        base.addLayout(side)
        assets = Path(__file__).parents[1] / "resources"
        logo = QLabel()
        logo.setPixmap(QIcon(str(assets / "logo/k.svg")).pixmap(42, 42))
        side.addWidget(logo)
        side.addWidget(label("K E R N S I G H T", "brand"))
        side.addWidget(label("Intelligence begins with visibility.", "muted"))
        self.nav = QListWidget()
        self.nav.setFixedWidth(212)
        self.nav.addItems(
            [
                "Dashboard",
                "Projects",
                "Scope Manager",
                "Findings",
                "Screenshots",
                "Run History",
                "Reports",
                "Diagnostics",
                "Settings",
            ]
        )
        for index in range(self.nav.count()):
            self.nav.item(index).setIcon(QIcon(str(assets / "icons" / f"{index}.svg")))
        side.addWidget(self.nav)
        side.addWidget(label("CREATED BY\nANUJ KUMAR SHARMA", "muted"))
        self.side = side
        body = QVBoxLayout()
        base.addLayout(body, 1)
        top = row(body)
        button(top, "Menu", self.toggle)
        top.addStretch()
        top.addWidget(label("LOCAL   /   OFFLINE", "muted"))
        self.projects = QComboBox()
        self.projects.setMinimumWidth(200)
        top.addWidget(self.projects)
        self.newButton = button(top, "+ Project", self.create, True)
        self.heading = label("", "heading")
        body.addWidget(self.heading)
        self.body = body
        self.panel = None
        self.bar = QProgressBar()
        self.bar.setRange(0, 0)
        self.bar.hide()
        self.statusBar().addPermanentWidget(self.bar)
        self.stop = button(
            row(body), "Pause import", lambda: self.job.requestInterruption()
        )
        self.stop.hide()
        self.reload()
        self.projects.currentIndexChanged.connect(self.render)
        self.nav.currentRowChanged.connect(self.render)
        self.nav.setCurrentRow(0)
        if self.s.cfg.ui.sidebar_collapsed:
            self.toggle()

    def toggle(self):
        hide = not self.nav.isHidden()
        for i in range(self.side.count()):
            self.side.itemAt(i).widget().setHidden(hide)

    def reload(self, p=None):
        self.projects.blockSignals(True)
        self.projects.clear()
        for r in self.s.rows("SELECT * FROM projects ORDER BY name"):
            self.projects.addItem(
                r["name"] + ("  [archived]" if r["archived"] else ""), r["id"]
            )
        if p is not None:
            self.projects.setCurrentIndex(self.projects.findData(p))
        self.projects.blockSignals(False)
        if self.nav.currentRow() >= 0:
            self.render()

    def create(self):
        name = ask(self, "New project name")
        if name:
            self.reload(self.s.create(name))

    def render(self, *args):
        if self.panel:
            self.body.removeWidget(self.panel)
            self.panel.hide()
            self.panel.deleteLater()
        self.panel = QWidget()
        fade = QGraphicsOpacityEffect(self.panel)
        self.panel.setGraphicsEffect(fade)
        self.transition = QPropertyAnimation(fade, b"opacity", self.panel)
        self.transition.setDuration(125)
        self.transition.setStartValue(0.70)
        self.transition.setEndValue(1.0)
        self.transition.start()
        self.body.insertWidget(2, self.panel, 1)
        self.page = QVBoxLayout(self.panel)
        self.page.setContentsMargins(0, 10, 0, 0)
        self.page.setSpacing(14)
        self.p = self.projects.currentData()
        i = self.nav.currentRow()
        self.heading.setText(self.nav.item(i).text())
        if not self.p and i not in (1, 7, 8):
            self.page.addWidget(
                label(
                    "Create a project to start. Its scope denies all hosts until you add rules.",
                    "metric",
                )
            )
            self.page.addStretch()
            return
        [
            self.dashboard,
            self.manage,
            self.scope,
            self.findings,
            self.gallery,
            self.history,
            self.reports,
            self.diagnostics,
            self.settings,
        ][i]()

    def table(self, records, layout=None):
        layout = layout or self.page
        table = QTableWidget()
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().hide()
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        table.verticalHeader().setDefaultSectionSize(36)
        if records:
            table.setColumnCount(len(records[0]))
            table.setHorizontalHeaderLabels(
                [k.replace("_", " ").title() for k in records[0]]
            )
            table.setRowCount(len(records))
            for i, r in enumerate(records):
                for j, v in enumerate(r.values()):
                    item = QTableWidgetItem()
                    item.setData(Qt.DisplayRole, v if v is not None else "-")
                    item.setData(Qt.UserRole, i)
                    table.setItem(i, j, item)
            table.resizeColumnsToContents()
            for col in range(table.columnCount()):
                table.setColumnWidth(col, min(400, table.columnWidth(col) + 18))
            table.setSortingEnabled(True)
            table.sortItems(
                0, Qt.DescendingOrder if "id" in records[0] else Qt.AscendingOrder
            )
            if self.nav.currentRow() != 0:
                table.selectRow(0)
            else:
                table.setSelectionMode(QAbstractItemView.NoSelection)
        else:
            layout.addWidget(label("No matching records yet.", "muted"))
        layout.addWidget(table, 1)

        def selected():
            if not table.currentItem():
                raise ValueError("Select a record first")
            return records[table.currentItem().data(Qt.UserRole)]

        return selected

    def dashboard(self):
        bar = row(self.page)
        stats = self.s.summary(self.p)
        for title, sql in [
            (
                "Completed imports",
                "SELECT count(*) FROM runs WHERE project=? AND state='Done'",
            ),
            (
                "Rejected rows",
                "SELECT coalesce(sum(rejected),0) FROM runs WHERE project=?",
            ),
        ]:
            value = self.s.db.execute(sql, (self.p,)).fetchone()[0]
            bar.addWidget(label(f"{value}\n{title}", "metric"))
        for state in ("Unverified", "Manually verified"):
            value = sum(r["total"] for r in stats if r["verification"] == state)
            bar.addWidget(label(f"{value}\n{state}", "metric"))
        if stats:
            self.page.addWidget(label("Review breakdown"))
            trend = row(self.page)
            breakdown = QVBoxLayout()
            trend.addLayout(breakdown, 1)
            self.table(stats, breakdown)
            recent = self.s.rows(
                "SELECT id,checkpoint-rejected accepted FROM runs WHERE project=? AND state='Done' ORDER BY id DESC LIMIT 5",
                self.p,
            )
            bars = QVBoxLayout()
            trend.addLayout(bars, 1)
            bars.addWidget(label("Accepted rows per import", "muted"))
            for r in recent:
                meter = QProgressBar()
                meter.setRange(0, max(1, max(t["accepted"] for t in recent)))
                meter.setValue(r["accepted"])
                meter.setFormat(f"Run {r['id']}     %v")
                bars.addWidget(meter)
            bars.addStretch()
        self.page.addWidget(label("Recent project activity"))
        self.table(
            self.s.rows(
                "SELECT id,strftime('%Y-%m-%d  %H:%M:%S',stamp) AS time_utc,action,run,reason FROM audit WHERE project=? ORDER BY id DESC LIMIT 30",
                self.p,
            )
        )
        button(self.page, "Preview local review file", self.ingest, True)

    def manage(self):
        if self.p:
            p = self.p
            r = self.s.project(p)
            bar = row(self.page)

            def rename():
                name = ask(self, "Project name", r["name"])
                if name:
                    self.s.change(p, "name", name)
                    self.reload(p)

            def archive():
                self.s.change(p, "archived", int(not r["archived"]))
                self.reload(p)

            def delete():
                name = ask(
                    self,
                    "Permanently delete the selected project and its history. Type its exact name.",
                )
                if name:
                    self.s.delete(p, name)
                    self.reload()

            button(bar, "Rename", rename)
            button(bar, "Restore project" if r["archived"] else "Archive", archive)
            button(bar, "Delete project", delete)
        self.table(self.s.rows("SELECT id,name,archived FROM projects"))
        self.page.addWidget(
            label(
                "Database snapshots exclude image files. Restore into a new folder.",
                "muted",
            )
        )
        bar = row(self.page)

        def save(project=None):
            path = file(self, True)
            if path:
                self.work(
                    lambda s, j: backup(s, path, project),
                    lambda _: self.statusBar().showMessage("Snapshot saved"),
                )

        def recover():
            path = file(self)
            if path:
                dest = file(self, True)
                if dest:
                    self.work(
                        lambda s, j: restore(path, dest),
                        lambda _: self.statusBar().showMessage(
                            "Restored to " + str(dest)
                        ),
                    )

        button(bar, "Backup workspace", save)
        if self.p:
            button(bar, "Backup selected project", lambda: save(self.p))
        button(bar, "Restore to new folder", recover)

    def scope(self):
        edit = QPlainTextEdit(self.s.project(self.p)["scope"])
        self.page.addWidget(
            label(
                "One domain, wildcard, IP or CIDR per line. Prefix exclusions with # exclude:",
                "muted",
            )
        )
        self.page.addWidget(edit)
        host = QLineEdit()
        host.setPlaceholderText("Host to preview against these rules")
        self.page.addWidget(host)
        result = label("Unsaved edits are discarded when leaving this page.")
        self.page.addWidget(result)
        bar = row(self.page)

        def load():
            path = file(self)
            if path:
                text = path.read_text(encoding="utf-8-sig")
                Policy.parse(text)
                edit.setPlainText(text)

        def check():
            policy = Policy.parse(edit.toPlainText())
            result.setText(
                policy.decide(host.text()).reason
                if host.text()
                else f"{len(policy.rules)} valid rules"
            )

        def save():
            self.s.change(self.p, "scope", edit.toPlainText())
            result.setText("Policy saved")

        def write():
            Policy.parse(edit.toPlainText())
            path = file(self, True)
            if path:
                with path.open("x", encoding="utf8") as out:
                    out.write(edit.toPlainText())

        button(bar, "Load file", load)
        button(bar, "Validate / Preview", check)
        button(bar, "Export", write)
        button(bar, "Save policy", save, True)

    def work(self, fn, done, pause=False):
        if self.job:
            raise ValueError("A job is already running")
        self.job = Job(self.s.root, fn)
        self.bar.show()
        self.stop.setVisible(pause)
        self.panel.setDisabled(True)
        self.nav.setDisabled(True)
        self.projects.setDisabled(True)
        self.newButton.setDisabled(True)

        def finish():
            job = self.job
            self.job = None
            self.panel.setEnabled(True)
            self.nav.setEnabled(True)
            self.projects.setEnabled(True)
            self.newButton.setEnabled(True)
            self.bar.hide()
            self.stop.hide()
            self.statusBar().clearMessage()
            if job.error:
                QMessageBox.warning(self, "Operation stopped", job.error)
            else:
                done(job.result)
            job.deleteLater()

        self.job.progress.connect(self.progress)
        self.job.finished.connect(finish)
        self.job.start()

    def progress(self, n):
        self.statusBar().showMessage(f"{n:,} rows processed")

    def closeEvent(self, e):
        if self.job:
            self.job.requestInterruption()
            self.statusBar().showMessage(
                "Finishing current batch. Close again after it stops."
            )
            e.ignore()
        else:
            e.accept()

    def ingest(self, run=None):
        path = file(self)
        if not path:
            return
        p = self.p

        def commit(preview):
            if preview.get("paused"):
                return
            token = preview.pop("token")
            dialog = QDialog(self)
            dialog.setWindowTitle("Import preview")
            layout = QVBoxLayout(dialog)
            layout.addWidget(label(json.dumps(preview, indent=2)))
            complete = QCheckBox("This is a complete snapshot")
            if not run:
                layout.addWidget(complete)
            button(layout, "Commit records", dialog.accept, True)
            if dialog.exec():
                full = complete.isChecked()
                self.work(
                    lambda s, j: process(
                        s,
                        p,
                        path,
                        False,
                        full,
                        run,
                        j.isInterruptionRequested,
                        j.progress.emit,
                        token,
                    ),
                    lambda _: self.render(),
                    True,
                )

        self.work(
            lambda s, j: process(
                s,
                p,
                path,
                resume=run,
                cancel=j.isInterruptionRequested,
                progress=j.progress.emit,
            ),
            commit,
            True,
        )

    def findings(self):
        search = QLineEdit()
        search.setPlaceholderText("Search stored records or review notes • Enter")
        self.page.addWidget(search)
        state = QComboBox()
        state.addItems(["All states"] + STATES)
        filters = row(self.page)
        filters.addWidget(state)
        severity = QComboBox()
        severity.addItem("All reported severities", "")
        for r in sorted({x["severity"] for x in self.s.summary(self.p)}):
            severity.addItem(r, r)
        filters.addWidget(severity)
        content = QVBoxLayout()
        self.page.addLayout(content, 1)
        size = self.s.cfg.ui.page_size
        offset = 0

        def show(start=0):
            nonlocal offset, selected
            offset = start
            while content.count():
                content.takeAt(0).widget().deleteLater()
            records = self.s.records(
                self.p,
                search.text(),
                size + 1,
                start,
                state.currentText() if state.currentIndex() else "",
                severity.currentData(),
            )
            prev.setEnabled(start > 0)
            after.setEnabled(len(records) > size)
            selected = self.table(records[:size], content)

        selected = None

        def review():
            r = selected()
            dialog = QDialog(self)
            dialog.setWindowTitle("Review")
            layout = QVBoxLayout(dialog)
            layout.addWidget(label(r["host"] + "  /  " + r["check"]))
            choice = QComboBox()
            choice.addItems(STATES)
            choice.setCurrentText(r["state"])
            layout.addWidget(choice)
            notes = QPlainTextEdit(r["notes"])
            layout.addWidget(notes)
            button(layout, "Save review", dialog.accept, True)
            if dialog.exec():
                self.s.review(
                    self.p, r["key"], choice.currentText(), notes.toPlainText()
                )
                show(offset)

        bar = row(self.page)
        prev = button(bar, "Previous", lambda: show(offset - size))
        after = button(bar, "Next", lambda: show(offset + size))

        def attach_image():
            from ..services.screenshots import attach

            key = selected()["key"]
            path = file(self)
            p = self.p
            if path:
                self.work(lambda s, j: attach(s, p, key, path), lambda _: show(offset))

        button(bar, "Attach image", attach_image)

        def single_report():
            self.preview([finding(self.s.project(self.p)["name"], selected())])

        button(bar, "Report", single_report)
        button(bar, "Review selected", review)
        button(bar, "Import", self.ingest, True)
        search.returnPressed.connect(show)
        severity.currentIndexChanged.connect(lambda _: show())
        state.currentIndexChanged.connect(lambda _: show())
        show()

    def history(self):
        selected = self.table(
            self.s.rows(
                "SELECT id,source,started,state,checkpoint,rejected,complete FROM runs WHERE project=? ORDER BY id DESC",
                self.p,
            )
        )
        button(
            self.page,
            "Resume selected pending import",
            lambda: self.ingest(selected()["id"]),
        )

        def diff():
            a = ask(self, "Earlier completed run ID")
            if not a:
                return
            b = ask(self, "Later completed run ID")
            if not b:
                return
            p = self.p
            self.work(
                lambda s, j: compare(s, p, int(a), int(b)),
                lambda data: self.preview([data]),
            )

        button(self.page, "Compare two runs", diff)

    def preview(self, items):
        dialog = QDialog(self)
        dialog.resize(680, 540)
        dialog.setWindowTitle("Report preview")
        layout = QVBoxLayout(dialog)
        if not items:
            QMessageBox.information(self, "Reports", "No matching reviews.")
            return
        layout.addWidget(
            label(
                f"{len(items):,} record(s). Preview limited to the first 50 rows and 50 entries per list. Export includes all matches.",
                "muted",
            )
        )
        sample = [
            {k: v[:50] if isinstance(v, list) else v for k, v in item.items()}
            for item in items[:50]
        ]
        text = QPlainTextEdit(json.dumps(sample, indent=2, ensure_ascii=False))
        text.setReadOnly(True)
        layout.addWidget(text)
        button(layout, "Export as .md, .pdf, .csv or .json", dialog.accept, True)
        if dialog.exec():
            path = file(self, True)
            if path:
                self.work(
                    lambda s, j: export(path, items),
                    lambda _: self.statusBar().showMessage("Export saved"),
                )

    def reports(self):
        p = self.p
        search = QLineEdit()
        search.setPlaceholderText("Filter by check, severity or host")
        self.page.addWidget(search)

        def show():
            query = search.text()
            name = self.s.project(p)["name"]
            self.work(
                lambda s, j: [finding(name, r) for r in s.records(p, query, limit=-1)],
                self.preview,
            )

        button(self.page, "Preview matching reviews", show, True)
        self.page.addStretch()

    def gallery(self):
        from PIL.ImageQt import ImageQt

        from ..services.screenshots import directory, gallery, read_image

        p = self.p
        folder = directory(self.s, p)
        content = QVBoxLayout()
        self.page.addLayout(content, 1)
        thumb = QLabel()
        self.page.addWidget(thumb)
        offset = 0
        selected = None

        def show(start):
            nonlocal offset, selected
            offset = start
            while content.count():
                content.takeAt(0).widget().deleteLater()
            records = gallery(self.s, p, start)
            prev.setEnabled(start > 0)
            after.setEnabled(len(records) > 50)
            selected = self.table(records[:50], content)
            table = content.itemAt(content.count() - 1).widget()

            def update():
                if not table.currentItem():
                    return
                try:
                    path = resolve_local(folder, selected()["reference"])
                    thumb.setPixmap(QPixmap.fromImage(ImageQt(read_image(path, True))))
                except (OSError, ValueError) as exc:
                    thumb.setText(str(exc))

            table.itemSelectionChanged.connect(update)
            thumb.clear()
            update()

        bar = row(self.page)
        prev = button(bar, "Previous", lambda: show(offset - 50))
        after = button(bar, "Next", lambda: show(offset + 50))
        show(0)
        self.page.addWidget(label(str(folder), "muted"))

        def view():
            path = resolve_local(folder, selected()["reference"])
            pix = QPixmap.fromImage(ImageQt(read_image(path)))
            d = QDialog(self)
            d.resize(820, 600)
            layout = QVBoxLayout(d)
            area = QScrollArea()
            image = QLabel()
            image.setPixmap(pix)
            image.adjustSize()
            area.setWidget(image)
            layout.addWidget(area)

            def save():
                target = file(d, True)
                if target:
                    with target.open("xb") as out:
                        out.write(path.read_bytes())

            button(layout, "Export original", save)
            d.exec()

        button(self.page, "Open selected screenshot", view)

    def diagnostics(self):
        info = {}
        status = label("Checking database integrity...", "metric")
        self.page.addWidget(status)
        save = button(
            self.page, "Preview diagnostic export", lambda: self.preview([info])
        )
        save.setEnabled(False)
        project = self.p

        def inspect(store, job):
            result = store.doctor()
            if project:
                result["scope_rules"] = len(
                    Policy.parse(store.project(project)["scope"]).rules
                )
            return result

        def ready(result):
            info.update(result)
            status.setText("    /    ".join(f"{k}  {v}" for k, v in info.items()))
            save.setEnabled(True)

        self.work(inspect, ready)
        search = QLineEdit()
        search.setPlaceholderText("Filter recent logs by severity or text")
        self.page.addWidget(search)
        logs = QPlainTextEdit()
        logs.setReadOnly(True)
        self.page.addWidget(logs)
        log_path = self.s.root / "logs/events.jsonl"
        lines = (
            log_path.read_text(encoding="utf8").splitlines()[-200:]
            if log_path.exists()
            else []
        )
        search.textChanged.connect(
            lambda text: logs.setPlainText(
                "\n".join(x for x in lines if text.lower() in x.lower())
            )
        )
        logs.setPlainText("\n".join(lines))

    def settings(self):
        path = self.s.root / "config.yaml"
        self.page.addWidget(label(str(path), "muted"))
        edit = QPlainTextEdit(path.read_text(encoding="utf8"))
        self.page.addWidget(edit)

        def save():
            import tempfile

            with tempfile.NamedTemporaryFile(
                dir=self.s.root, delete=False, suffix=".yaml", mode="w", encoding="utf8"
            ) as f:
                f.write(edit.toPlainText())
            tmp = Path(f.name)
            try:
                cfg = load_config(tmp)
                for name in (*cfg.paths.model_dump().values(), cfg.backup.directory):
                    if resolve_local(self.s.root, name) == path:
                        raise ValueError("Path conflicts with config.yaml")
                if (
                    QMessageBox.question(
                        self, "Settings", "Replace settings and apply on restart?"
                    )
                    == QMessageBox.Yes
                ):
                    tmp.replace(path)
                    self.statusBar().showMessage("Restart to apply settings")
            finally:
                tmp.unlink(missing_ok=True)

        button(self.page, "Validate and save", save, True)
