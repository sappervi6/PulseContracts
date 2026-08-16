# app/document_parser.py
# Turns PDFs/DOCX/TXT into page-tagged text. No OCR here -- if you hand this
# a scanned image pretending to be a PDF, you'll get empty pages and you'll
# deserve it.

import re
from pathlib import Path
from typing import List, Tuple

from pypdf import PdfReader
from docx import Document as DocxDocument

from app.config import settings

SECTION_PATTERN = re.compile(
    r"^\s*((?:SECTION\s+)?\d{1,3}(?:\.\d{1,3}){0,4})\b.{0,80}$",
    re.IGNORECASE | re.MULTILINE,
)


def extract_pages(stored_path: str, original_filename: str) -> List[Tuple[int, str]]:
    """Returns list of (page_number, text). page_number is 1-indexed for PDFs.
    For DOCX/TXT there's no real concept of a page, so we synthesize pseudo-pages
    by paragraph blocks and are honest about it downstream."""
    ext = Path(original_filename).suffix.lower()

    if ext == ".pdf":
        reader = PdfReader(stored_path)
        pages = []
        for i, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:
                text = ""
            pages.append((i, text))
        return pages

    if ext == ".docx":
        doc = DocxDocument(stored_path)
        paras = [p.text for p in doc.paragraphs if p.text.strip()]
        # Synthesize pseudo-pages of ~40 paragraphs each; DOCX has no fixed pagination.
        pages = []
        chunk_size = 40
        for i in range(0, len(paras), chunk_size):
            block = "\n".join(paras[i:i + chunk_size])
            pages.append((i // chunk_size + 1, block))
        return pages or [(1, "")]

    # Plain text fallback
    text = Path(stored_path).read_text(encoding="utf-8", errors="ignore")
    blocks = text.split("\f")  # honor form-feed page breaks if present
    if len(blocks) == 1:
        # synthesize pseudo-pages by character count
        size = 3000
        blocks = [text[i:i + size] for i in range(0, len(text), size)] or [""]
    return [(i + 1, b) for i, b in enumerate(blocks)]


def detect_section(text: str) -> str:
    match = SECTION_PATTERN.search(text)
    return match.group(1) if match else ""


def build_tagged_pages(pages: List[Tuple[int, str]]) -> List[dict]:
    """Attach a detected section heading per page for citation purposes."""
    out = []
    for page_num, text in pages:
        out.append({
            "page_number": page_num,
            "section": detect_section(text),
            "text": text,
        })
    return out


def build_windows(tagged_pages: List[dict], max_chars: int, overlap: int) -> List[dict]:
    """Group tagged pages into LLM-context-sized windows, each tagged with
    [PAGE N] markers so the model can cite where a claim came from. Overlap
    keeps requirements that straddle a page break from getting orphaned."""
    windows = []
    current_text = ""
    current_pages = []

    def flush():
        if current_text.strip():
            windows.append({
                "text": current_text.strip(),
                "page_range": f"{current_pages[0]}-{current_pages[-1]}" if len(current_pages) > 1 else str(current_pages[0]),
                "pages": list(current_pages),
            })

    for pg in tagged_pages:
        marker = f"\n[PAGE {pg['page_number']}]\n"
        addition = marker + pg["text"]
        if len(current_text) + len(addition) > max_chars and current_text:
            flush()
            # start new window with overlap tail of previous text
            tail = current_text[-overlap:] if overlap else ""
            current_text = tail + addition
            current_pages = [pg["page_number"]]
        else:
            current_text += addition
            current_pages.append(pg["page_number"])

    flush()
    return windows or [{"text": "", "page_range": "1", "pages": [1]}]
