import os
import base64
from unittest.mock import patch
from PySide6.QtWidgets import QMessageBox
import tempfile
import unittest
from email.message import EmailMessage
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from docx import Document
from reader import Reader
from maildata import Mail, load_settings, remember

app = QApplication.instance() or QApplication([])


class ReaderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.file = self.root / "пример.eml"
        msg = EmailMessage()
        msg["Subject"] = "Тест письма"
        msg["From"] = "Иван <ivan@example.org>"
        msg["To"] = "test@example.org"
        msg["X-Test"] = "1"
        msg["X-Test"] = "2"
        msg.set_content("Привет", charset="windows-1251")
        self.msg = msg
        self.file.write_bytes(msg.as_bytes())

    def test_recent(self):
        data = {"recent": []}
        for i in range(17):
            remember(data, self.root / f"{i}.eml")
        remember(data, self.root / "4.eml")
        self.assertEqual(len(set(data["recent"])), 15)
        self.assertEqual(Path(data["recent"][0]).name, "4.eml")
        self.assertEqual(Path(data["recent"][-1]).name, "2.eml")

    def test_attachments(self):
        gif = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")
        self.msg.add_alternative('<img src="cid:logo%40test"><img src="https://example.org/x">',
                                 subtype="html")
        self.msg.get_payload()[1].add_related(gif, maintype="image", subtype="gif",
                                             cid="<logo@test>", filename="logo.gif")
        for data in (b"first", b"second"):
            self.msg.add_attachment(data, maintype="application", subtype="pdf",
                                    filename="../счёт.pdf")
        self.file.write_bytes(self.msg.as_bytes())
        w = Reader(self.root)
        w.open_file(self.file)
        self.assertEqual(w.attachments.count(), 3)
        self.assertTrue(w.mail.files[-1].inline)
        self.assertNotIn("https:", w.mail.body)
        self.assertEqual(w.text.count("\ufffc"), 1)
        with patch("reader.QFileDialog.getExistingDirectory", return_value=str(self.root)):
            w.attachments.setCurrentRow(1)
            w.save_files(False)
            self.assertEqual((self.root / "счёт.pdf").read_bytes(), b"second")
            w.save_files(True)
            self.assertEqual((self.root / "счёт (2).pdf").read_bytes(), b"first")
            self.assertEqual((self.root / "счёт (3).pdf").read_bytes(), b"second")
            self.assertEqual((self.root / "logo.gif").read_bytes(), gif)
        with patch("reader.QMessageBox.question", return_value=QMessageBox.Yes), \
             patch("reader.QDesktopServices.openUrl", return_value=True) as launch:
            w.attachments.itemActivated.emit(w.attachments.currentItem())
            self.assertEqual(Path(launch.call_args.args[0].toLocalFile()).read_bytes(), b"second")
        word = self.root / "inline.docx"
        w.mail.word(word, w.text)
        self.assertEqual(len(Document(word).inline_shapes), 1)
        w.close()

    def test_exports(self):
        self.assertIn("Привет", Mail(self.file).body)
        self.msg.add_alternative('<script>bad()</script><img src="file:///x">'
                                 '<b>Здравствуйте</b><p>Проверка</p>' * 45, subtype="html")
        self.msg.add_attachment(b"123", maintype="application", subtype="pdf", filename="счёт.pdf")
        self.file.write_bytes(self.msg.as_bytes())
        w = Reader(self.root)
        w.open_file(self.file)
        self.assertIn("счёт.pdf", w.view.toPlainText())
        self.assertNotIn("bad()", w.text)
        self.assertNotIn("file:", w.mail.body)
        self.assertEqual(w.headers.toPlainText().count("X-Test:"), 2)
        w.menu.actions()[0].trigger()
        self.assertIn("Здравствуйте", app.clipboard().text())
        pdf, word = self.root / "test.pdf", self.root / "test.docx"
        w.pdf(pdf)
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
        w.mail.word(word, w.text)
        self.assertIn("Здравствуйте", Document(word).paragraphs[-1].text)
        QTimer.singleShot(300, lambda: app.activeModalWidget().reject())
        w.print_mail(True)
        w.close()
        self.assertEqual(load_settings(w.path)["recent"], [str(self.file)])
        w.clear_history()
        self.assertEqual(load_settings(w.path)["recent"], [])


if __name__ == "__main__":
    unittest.main()
