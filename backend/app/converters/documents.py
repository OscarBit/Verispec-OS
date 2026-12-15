from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

import docx
import markdown
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer

_EXTERNAL_MD_IMG_RE = re.compile(r"!\[([^\]]*)\]\(\s*(?:https?|file|ftp)://[^)]+\)", re.IGNORECASE)
_EXTERNAL_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(\s*(?:https?|file|ftp)://[^)]+\)", re.IGNORECASE)
_EXTERNAL_HTML_ATTR_RE = re.compile(
    r"""\s(?:src|href|action|data)\s*=\s*(?:"(?:https?|file|ftp)://[^"]*"|'(?:https?|file|ftp)://[^']*')""",
    re.IGNORECASE,
)


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data:
            self._parts.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in {"p", "br", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr"}:
            self._parts.append("\n")

    def get_text(self) -> str:
        raw = "".join(self._parts)
        lines = [line.strip() for line in raw.splitlines()]
        return "\n".join(line for line in lines if line)


def _strip_external_markdown(md_text: str) -> str:
    cleaned = _EXTERNAL_MD_IMG_RE.sub(r"[removed external image: \1]", md_text)
    return _EXTERNAL_MD_LINK_RE.sub(r"\1", cleaned)


def _strip_external_html(html_text: str) -> str:
    return _EXTERNAL_HTML_ATTR_RE.sub("", html_text)


def _read_document_as_text_blocks(src_path: Path, source_format: str) -> tuple[str, str]:
    """Return (plain_text, safe_html) from any supported document source."""
    if source_format == "txt":
        text = src_path.read_text(encoding="utf-8")
        safe_html = "<pre>" + html.escape(text) + "</pre>"
        return text, safe_html

    if source_format == "md":
        md_text = _strip_external_markdown(src_path.read_text(encoding="utf-8"))
        rendered = markdown.markdown(md_text, extensions=["tables", "fenced_code"])
        safe_html = _strip_external_html(rendered)
        extractor = _HTMLTextExtractor()
        extractor.feed(safe_html)
        return extractor.get_text() or md_text, safe_html

    if source_format == "html":
        safe_html = _strip_external_html(src_path.read_text(encoding="utf-8"))
        extractor = _HTMLTextExtractor()
        extractor.feed(safe_html)
        return extractor.get_text(), safe_html

    if source_format == "pdf":
        reader = PdfReader(str(src_path))
        pages = [(page.extract_text() or "").strip() for page in reader.pages]
        text = "\n\n".join(p for p in pages if p)
        paragraphs = "".join(f"<p>{html.escape(line)}</p>" for line in text.splitlines() if line)
        return text, f"<html><body>{paragraphs}</body></html>"

    if source_format == "docx":
        document = docx.Document(str(src_path))
        # Strip external relationships in memory (RN-02)
        for rel_id, rel in list(document.part.rels.items()):
            if getattr(rel, "is_external", False):
                del document.part.rels[rel_id]
        lines = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    lines.append(row_text)
        text = "\n".join(lines)
        paragraphs = "".join(f"<p>{html.escape(line)}</p>" for line in lines)
        return text, f"<html><body>{paragraphs}</body></html>"

    raise ValueError(f"Unsupported document source: {source_format}")


def _write_pdf(text: str, dst_path: Path) -> None:
    styles = getSampleStyleSheet()
    story: list[Flowable] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
        else:
            story.append(Paragraph(xml_escape(stripped), styles["Normal"]))
            story.append(Spacer(1, 4))
    if not story:
        story.append(Paragraph("(Empty document)", styles["Normal"]))
    doc = SimpleDocTemplate(str(dst_path), pagesize=letter)
    doc.build(story)


def _write_docx(text: str, dst_path: Path) -> None:
    document = docx.Document()
    for line in text.splitlines():
        if line.strip():
            document.add_paragraph(line)
    document.save(str(dst_path))


def convert_document(
    src_path: Path, dst_path: Path, source_format: str, target_format: str
) -> Path:
    """Zero-egress local document conversion across MD, HTML, TXT, PDF, and DOCX."""
    plain_text, safe_html = _read_document_as_text_blocks(src_path, source_format)

    if target_format == "txt":
        dst_path.write_text(plain_text, encoding="utf-8")
    elif target_format == "md":
        dst_path.write_text(plain_text, encoding="utf-8")
    elif target_format == "html":
        doc_html = (
            safe_html
            if "<html" in safe_html.lower()
            else (
                "<!DOCTYPE html><html><head><meta charset='utf-8'></head>"
                f"<body>{safe_html}</body></html>"
            )
        )
        dst_path.write_text(doc_html, encoding="utf-8")
    elif target_format == "pdf":
        _write_pdf(plain_text, dst_path)
    elif target_format == "docx":
        _write_docx(plain_text, dst_path)
    else:
        raise ValueError(f"Unsupported document target: {target_format}")

    return dst_path
