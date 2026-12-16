import json
import sys
import tempfile
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import (QColor, QFont, QIcon, QKeySequence,
                           QPainter, QPen, QPixmap, QShortcut, QTextDocument)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                               QListWidget, QListWidgetItem, QMainWindow, QMenu,
                               QMessageBox, QPushButton, QTabWidget, QTextEdit,
                               QVBoxLayout, QWidget)

from maildata import Mail, atomic_write, load_settings, remember

HOME = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


def icon():
    pm = QPixmap(128, 128)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1464ce"))
    p.drawRoundedRect(2, 2, 124, 124, 27, 27)
    p.setPen(QPen(QColor("white"), 7))
    p.drawRoundedRect(20, 34, 88, 62, 7, 7)
    p.drawLine(22, 39, 64, 71)
    p.drawLine(64, 71, 106, 39)
    p.end()
    return pm


STYLE = """
QMainWindow, QWidget#base { background:#eef3fa; }
QLabel {color:#183455;}
QPushButton {color:#203e61; background:white; border:1px solid #cdd9e8;
             padding:8px 13px; border-radius:6px;}
QPushButton:hover {background:#e0edff;}
QPushButton#open {background:#1663cc; color:white; font-weight:600;}
QPushButton#open:hover {background:#1054aa;}
QPushButton:disabled {color:#8294ad; background:#f7faff;}
QTextEdit, QListWidget {background:white; color:#172d46; border:0; selection-background-color:#236dcc; selection-color:white;}
QListWidget {border-radius:8px;}
QListWidget::item {padding:10px 5px; border-bottom:1px solid #edf2f8;}
QListWidget::item:selected {background:#dbeaff;color:#104789;}
QTabWidget::pane {border:0; background:white;}
QTabBar::tab {padding:9px 18px; color:#496684;}
QTabBar::tab:selected {background:white; color:#145bbb; font-weight:600;}
"""


class Reader(QMainWindow):
    def __init__(self, folder=HOME):
        super().__init__()
        self.path = folder / "settings.json"
        self.data = load_settings(self.path)
        self.mail = None
        self.setWindowTitle("EML Reader")
        self.resize(1100, 720)
        geometry = self.data.get("geometry")
        if isinstance(geometry, str):
            self.restoreGeometry(QByteArray.fromBase64(geometry.encode()))
        self.setAcceptDrops(True)
        base = QWidget(objectName="base")
        self.setCentralWidget(base)
        layout = QVBoxLayout(base)
        layout.setContentsMargins(18, 14, 18, 10)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        bar.addWidget(QLabel("<b>EML Reader</b>   "))
        self.actions = []

        def button(title, handler, key=None):
            btn = QPushButton(title)
            bar.addWidget(btn)
            btn.clicked.connect(handler)
            if key:
                btn.setToolTip(key)
                QShortcut(QKeySequence(key), self, activated=handler)
            self.actions.append(btn)
            return btn

        button("Открыть…", self.choose, "Ctrl+O").setObjectName("open")
        self.actions.clear()
        bar.addStretch()
        copy = QPushButton("Копировать")
        bar.addWidget(copy)
        self.actions.append(copy)
        self.menu = QMenu(copy)
        copy.setMenu(self.menu)
        button("Предпросмотр", lambda: self.print_mail(True), "Ctrl+Shift+P")
        button("Печать", lambda: self.print_mail(False), "Ctrl+P")
        for ext, title in [("pdf", "PDF"), ("docx", "Word")]:
            button(title, lambda checked=False, e=ext: self.export(e))
        for btn in self.actions:
            btn.setEnabled(False)

        row = QHBoxLayout()
        layout.addLayout(row, 1)
        left = QVBoxLayout()
        row.addLayout(left)
        left.addWidget(QLabel("   <b>Недавние письма</b>"))
        self.history = QListWidget()
        self.history.setFixedWidth(222)
        self.history.itemClicked.connect(self.reopen)
        self.history.itemActivated.connect(self.reopen)
        left.addWidget(self.history)
        clear = QPushButton("Очистить историю")
        clear.clicked.connect(self.clear_history)
        left.addWidget(clear)
        self.refresh()
        self.tabs = QTabWidget()
        row.addWidget(self.tabs, 1)
        self.view, self.headers = QTextEdit(), QTextEdit()
        for widget, name in [(self.view, "Письмо"), (self.headers, "Все заголовки")]:
            widget.setReadOnly(True)
            widget.setAcceptDrops(False)
            widget.document().setDocumentMargin(24)
            self.tabs.addTab(widget, name)
        self.temp = tempfile.TemporaryDirectory(prefix="EMLReader-", ignore_cleanup_errors=True)
        panel = QWidget()
        box = QVBoxLayout(panel)
        buttons = QHBoxLayout()
        box.addLayout(buttons)
        self.attachments = QListWidget()
        self.attachments.setAcceptDrops(False)
        self.attachments.itemActivated.connect(self.open_attachment)
        for caption, action in [
            ("Открыть", self.open_attachment),
            ("Сохранить в папку…", lambda: self.save_files(False)),
            ("Сохранить все…", lambda: self.save_files(True)),
        ]:
            button_widget = QPushButton(caption)
            button_widget.clicked.connect(action)
            buttons.addWidget(button_widget)
        buttons.addStretch()
        box.addWidget(self.attachments)
        box.addWidget(QLabel("Двойной щелчок открывает временную копию. Для работы с файлом сохраните его в папку."))
        self.file_tab = self.tabs.addTab(panel, "Вложения (0)")
        self.tabs.setTabEnabled(self.file_tab, False)
        self.view.setHtml("<center><br><br><br><h2>Откройте письмо</h2>"
                          "Перетащите сюда файл .eml или нажмите Ctrl+O</center>")
        self.status = QLabel("Готово")
        self.status.setTextFormat(Qt.PlainText)
        self.status.setMinimumWidth(0)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def open_attachment(self):
        row = self.attachments.currentRow()
        if row < 0:
            return
        item = self.mail.files[row]
        allowed = ".pdf .doc .docx .xls .xlsx .ppt .pptx .rtf .txt .csv .png .jpg .jpeg .gif .bmp .webp .tif .tiff .zip .rar .7z .odt .ods .eml .mp3 .mp4"
        if Path(item.name).suffix.lower() not in allowed.split():
            QMessageBox.information(self, "Вложение", "Для этого типа файла доступно только сохранение в папку.")
            return
        if QMessageBox.question(self, "Открыть вложение?",
                                f"Откройте файл только если доверяете отправителю.\n\n{item.name}",
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            path = item.save(Path(self.temp.name))
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
                raise OSError("Не удалось запустить программу для этого типа файла.")
        except OSError as error:
            QMessageBox.warning(self, "Вложение", str(error))

    def save_files(self, save_all):
        row = self.attachments.currentRow()
        if row < 0 and not save_all:
            return
        items = self.mail.files if save_all else [self.mail.files[row]]
        folder = QFileDialog.getExistingDirectory(self, "Папка для вложений", str(self.current.parent))
        if not folder:
            return
        saved, errors = [], []
        for item in items:
            try:
                saved.append(item.save(Path(folder)))
            except OSError as error:
                errors.append(f"{item.name} — {error}")
        result = str(saved[0]) if len(saved) == 1 else folder
        self.status.setText(f"Сохранено файлов {len(saved)} из {len(items)}  •  {result}")
        if errors:
            QMessageBox.warning(self, "Не удалось сохранить файлы", "\n".join(errors))

    def refresh(self):
        self.history.clear()
        for path in self.data["recent"]:
            item = QListWidgetItem(Path(path).name)
            item.setToolTip(path)
            self.history.addItem(item)

    def save(self):
        self.data["geometry"] = self.saveGeometry().toBase64().data().decode()
        try:
            atomic_write(self.path, lambda p: p.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"))
        except OSError as error:
            self.status.setText(f"Не удалось сохранить настройки рядом с программой. {error}")

    def closeEvent(self, event):
        self.save()
        super().closeEvent(event)

    def clear_history(self):
        self.data["recent"] = []
        self.refresh()
        self.save()

    def reopen(self, item):
        self.open_file(Path(item.toolTip()))

    def choose(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Открыть письмо",
            str(Path(self.data["recent"][0]).parent) if self.data["recent"] else "",
            "Письма (*.eml)")
        if filename:
            self.open_file(Path(filename))

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() and url.path().lower().endswith(".eml")
               for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.isLocalFile() and url.path().lower().endswith(".eml"):
                self.open_file(Path(url.toLocalFile()))
                event.acceptProposedAction()
                break

    def open_file(self, path):
        path = path.absolute()
        try:
            mail = Mail(path)
            body = QTextDocument()
            body.setHtml(mail.body)
            text = body.toPlainText()
        except Exception as error:
            QMessageBox.warning(self, "Не удалось открыть письмо", str(error))
            return
        self.mail, self.text, self.current = mail, text, path
        self.attachments.clear()
        for item in mail.files:
            kind = "   •   Встроенное изображение" if item.inline else ""
            self.attachments.addItem(f"{item.name}     {len(item.data) / 1024:.1f} КБ{kind}")
        self.attachments.setCurrentRow(0)
        self.tabs.setTabEnabled(self.file_tab, bool(mail.files))
        self.tabs.setTabText(self.file_tab, f"Вложения ({len(mail.files)})")
        self.setWindowTitle(f"{path.name} — EML Reader")
        self.view.setHtml(mail.html)
        headers = "\n".join(f"{k}: {v}" for k, v in mail.headers)
        self.headers.setPlainText(headers)
        self.tabs.setCurrentIndex(0)
        self.menu.clear()

        def add(menu, name, value):
            menu.addAction(name, lambda: QApplication.clipboard().setText(value))

        text = text.replace("\ufffc", "[Изображение]")
        add(self.menu, "Всё письмо", headers + "\n\n" + text)
        add(self.menu, "Текст письма", text)
        add(self.menu, "Все заголовки", headers)
        self.menu.addSeparator()
        for label, value in mail.fields:
            add(self.menu, label, value)
        fields = self.menu.addMenu("Отдельный заголовок")
        for key, value in mail.headers:
            add(fields, f"{key} — {value[:40]}".replace("&", "&&"), value)
        for btn in self.actions:
            btn.setEnabled(True)
        remember(self.data, path)
        self.refresh()
        self.history.setCurrentRow(0)
        self.status.setText(str(path))
        self.save()

    def print_mail(self, preview):
        if not self.mail:
            return
        printer = QPrinter(QPrinter.HighResolution)
        printer.setDocName(self.mail.subject)
        if preview:
            dialog = QPrintPreviewDialog(printer, self)
            dialog.paintRequested.connect(self.view.document().print_)
            dialog.resize(900, 700)
            dialog.exec()
        elif QPrintDialog(printer, self).exec():
            self.view.document().print_(printer)

    def pdf(self, path):
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(str(path))
        self.view.document().print_(printer)
        if not path.stat().st_size:
            raise OSError("Не удалось создать PDF.")

    def export(self, ext):
        dialog = QFileDialog(self, "Экспорт", str(self.current.parent))
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setDefaultSuffix(ext)
        dialog.setNameFilter(f"{ext.upper()} (*.{ext})")
        dialog.selectFile(self.current.with_suffix("." + ext).name)
        if not dialog.exec():
            return
        target = Path(dialog.selectedFiles()[0])
        try:
            if target.suffix.lower() != "." + ext:
                raise ValueError(f"Укажите расширение .{ext}")
            atomic_write(target, self.pdf if ext == "pdf" else lambda p: self.mail.word(p, self.text))
            self.status.setText(f"Сохранено  •  {target}")
        except Exception as error:
            QMessageBox.warning(self, "Ошибка экспорта", str(error))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLE)
    app.setWindowIcon(QIcon(icon()))
    window = Reader()
    window.show()
    if len(sys.argv) > 1:
        window.open_file(Path(sys.argv[1]))
    sys.exit(app.exec())
