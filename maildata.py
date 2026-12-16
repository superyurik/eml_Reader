import base64
import json
import mimetypes
from dataclasses import dataclass
from io import BytesIO
from urllib.parse import unquote
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QImageReader
from docx.shared import Pt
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


@dataclass
class Attachment:
    name: str
    data: bytes
    inline: bool = False

    def save(self, folder):
        path = folder / self.name
        for n in range(1, 10001):
            target = path if n == 1 else path.with_name(f"{path.stem} ({n}){path.suffix}")
            try:
                output = target.open("xb")
            except FileExistsError:
                continue
            try:
                with output:
                    output.write(self.data)
            except OSError:
                target.unlink(missing_ok=True)
                raise
            return target
        raise FileExistsError(self.name)


def filename(part, number):
    ext = ".eml" if part.get_content_type() == "message/rfc822" else (
        mimetypes.guess_extension(part.get_content_type()) or ".bin")
    name = re.split(r"[/\\]", part.get_filename() or "")[-1]
    name = re.sub(r'[\x00-\x1f<>:"|?*\u202a-\u202e\u2066-\u2069]', "_", name).strip(" .")
    if not name:
        name = f"Вложение {number}{ext}"
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]", name.split(".")[0].strip(), re.I):
        name = "_" + name
    return name if len(name) <= 150 else name[:125] + Path(name).suffix[:20]


def parts(msg, body):
    if msg is body:
        return
    if msg.get_content_maintype() == "multipart" and msg.is_multipart():
        for child in msg.iter_parts():
            yield from parts(child, body)
    elif (msg.is_attachment() or msg.get_filename() or
          msg.get_content_type() not in ("text/plain", "text/html")):
        yield msg


def image_png(raw):
    buf = QBuffer()
    buf.setData(raw)
    buf.open(QIODevice.ReadOnly)
    reader = QImageReader(buf)
    if bytes(reader.format()) not in (b"png", b"gif", b"jpeg", b"bmp", b"webp"):
        return None
    size = reader.size()
    if not size.isValid() or size.width() * size.height() > 16000000:
        return None
    image = reader.read()
    out = QBuffer()
    out.open(QIODevice.WriteOnly)
    if image.save(out, "PNG"):
        return bytes(out.data()), image.width()


def safe_html(source, resources, images):
    soup = BeautifulSoup(source, "html.parser")
    for tag in soup.find_all(["head", "style", "script", "iframe", "object", "svg"]):
        tag.decompose()
    allowed = set("p div br strong b em i u s blockquote pre code ul ol li h1 h2 h3 h4 h5 h6 table tr td th hr sub sup".split())
    for tag in soup.find_all(True):
        if tag.name == "img":
            src = unquote(tag.get("src", "")).strip().casefold()
            item = resources.get(src)
            png = image_png(item.data) if item else None
            if png:
                item.inline = True
                data, width = png
                requested = str(tag.get("width", ""))
                if re.fullmatch(r"[1-9]\d{0,4}", requested):
                    width = int(requested)
                width = min(width, 680)
                images.append((data, width))
                tag.attrs = {"src": "data:image/png;base64," + base64.b64encode(data).decode(),
                             "width": str(width)}
            else:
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
        part = msg.get_body(preferencelist=("html", "plain"))
        self.files, self.images, resources = [], [], {}
        for i, p in enumerate(parts(msg, part), 1):
            payload = p.get_payload(decode=True)
            if payload is None and p.is_multipart():
                payload = p.get_payload(0).as_bytes(policy=policy.SMTP)
            item = Attachment(filename(p, i), payload or b"")
            self.files.append(item)
            cid = str(p.get("Content-ID", "")).strip(" <>\t")
            if cid:
                resources[("cid:" + cid).casefold()] = item
            for key in (p.get("Content-Location"), item.name):
                if key:
                    resources.setdefault(unquote(str(key)).casefold(), item)
        source = decode(part) if part else ""
        if part and part.get_content_subtype() == "html":
            body = safe_html(source, resources, self.images)
        else:
            body = escape(source.replace("\r\n", "\n")).replace("\n", "<br>")
        self.files.sort(key=lambda f: f.inline)
        names = [f.name for f in self.files if not f.inline]
        if names:
            self.fields.append(("Вложения", ", ".join(names)))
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
        chunks = clean(text).split("\ufffc")
        paragraph = doc.add_paragraph(chunks[0])
        for i, chunk in enumerate(chunks[1:]):
            if i < len(self.images):
                data, width = self.images[i]
                paragraph.add_run().add_picture(BytesIO(data), width=Pt(min(width * .75, 430)))
            paragraph.add_run(chunk)
        doc.save(str(path))
