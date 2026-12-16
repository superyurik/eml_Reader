import json
import os
import re
import tempfile
from email import policy
from email.parser import BytesParser
from html import escape
from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document

LABELS = {"subject": "Тема", "from": "От", "to": "Кому", "cc": "Копия",
          "bcc": "Скрытая копия", "reply-to": "Ответить", "date": "Дата"}


def clean(value):
    return re.sub(r'[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]', '�', str(value))


def load_settings(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("recent"), list):
            data["recent"] = [p for p in data["recent"] if isinstance(p, str) and
                              p.lower().endswith(".eml") and "\0" not in p][:15]
            return data
    except (OSError, ValueError):
        pass
    return {"recent": []}


def atomic_write(path, writer):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
    try:
        writer(temp)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def remember(data, path):
    key = os.path.normcase(str(path))
    data["recent"] = [str(path)] + [p for p in data["recent"]
                                     if os.path.normcase(p) != key][:14]


def decode(part):
    payload = part.get_payload(decode=True) or b""
    for encoding in (part.get_content_charset(), "utf-8-sig", "cp1251"):
        if encoding:
            try:
                return clean(payload.decode(encoding))
            except (UnicodeError, LookupError, ValueError):
                pass
    return clean(payload.decode("utf-8", "replace"))


def safe_html(source):
    soup = BeautifulSoup(source, "html.parser")
    for tag in soup.find_all(["head", "style", "script", "iframe", "object", "svg"]):
        tag.decompose()
    allowed = set("p div br strong b em i u s blockquote pre code ul ol li h1 h2 h3 h4 h5 h6 table tr td th hr sub sup".split())
    for tag in soup.find_all(True):
        if tag.name == "img":
            tag.replace_with(tag.get("alt") or "[Изображение]")
        elif tag.name in allowed:
            tag.attrs.clear()
        else:
            tag.unwrap()
    return str(soup)


class Mail:
    def __init__(self, path):
        if path.suffix.lower() != ".eml":
            raise ValueError("Выберите файл .eml")
        msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
        if not msg.keys():
            raise ValueError("В файле нет заголовков письма.")
        self.headers = [(k, clean(v)) for k, v in msg.items()]
        self.fields = [(label, value) for key, label in LABELS.items()
                       for name, value in self.headers if name.lower() == key]
        self.subject = clean(msg.get("Subject") or "(Без темы)")
        self.files = [clean(p.get_filename() or p.get_content_type()) for p in msg.iter_attachments()]
        if self.files:
            self.fields.append(("Вложения", ", ".join(self.files)))
        part = msg.get_body(preferencelist=("html", "plain"))
        source = decode(part) if part else ""
        if part and part.get_content_subtype() == "html":
            body = safe_html(source)
        else:
            body = escape(source.replace("\r\n", "\n")).replace("\n", "<br>")
        self.body = body or "<i>Письмо без текста</i>"
        info = "".join(f'<p><b>{label}</b> &nbsp; {escape(value)}</p>'
                       for label, value in self.fields if label != "Тема")
        self.html = f'<h2>{escape(self.subject)}</h2>{info}<hr><br>{self.body}'

    def word(self, path, text):
        doc = Document()
        doc.add_heading(self.subject, 1)
        for key, value in self.fields:
            if key != "Тема":
                p = doc.add_paragraph()
                p.add_run(key + ": ").bold = True
                p.add_run(value)
        doc.add_paragraph(clean(text))
        doc.save(str(path))
