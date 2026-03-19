"""
utils/pdf_loader.py
-------------------
Loads PDF or TXT contracts, cleans the text, and returns
a list of paragraphs ready for clause detection.
No API key needed — runs fully offline.
"""

import re
from pathlib import Path

try:
    import PyPDF2
except ImportError:
    raise ImportError("Run: pip install PyPDF2==3.0.1")


def load_pdf(file_path: str) -> str:
    """Extract raw text from a PDF or TXT file."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if path.suffix.lower() not in (".pdf", ".txt"):
        raise ValueError(f"Unsupported file type '{path.suffix}'. Use .pdf or .txt")

    # Plain text — just read it
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore")

    # PDF extraction
    pages = []
    with open(file_path, "rb") as fh:
        reader = PyPDF2.PdfReader(fh)
        if len(reader.pages) == 0:
            raise ValueError("The PDF has no pages.")
        for i, page in enumerate(reader.pages):
            try:
                pages.append(page.extract_text() or "")
            except Exception as e:
                print(f"[WARNING] Skipping page {i+1}: {e}")

    text = "\n".join(pages)
    if not text.strip():
        raise ValueError(
            "No text extracted. The PDF might be a scanned image — "
            "please use a text-based PDF or a .txt file."
        )
    return text


def clean_text(raw: str) -> str:
    """Normalise whitespace, remove page numbers and artifacts."""
    text = re.sub(r"[ \t]+", " ", raw)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n\s*[-–]?\s*\d+\s*[-–]?\s*\n", "\n", text)
    text = re.sub(r"\bPage\s+\d+\s+of\s+\d+\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_into_paragraphs(text: str) -> list[str]:
    """Split cleaned text into meaningful paragraphs."""
    paragraphs = [p.strip() for p in text.split("\n\n")]
    return [p for p in paragraphs if len(p.split()) > 6]


def load_contract(file_path: str) -> list[str]:
    """Full pipeline: load → clean → split into paragraphs."""
    raw = load_pdf(file_path)
    cleaned = clean_text(raw)
    paragraphs = split_into_paragraphs(cleaned)
    if not paragraphs:
        raise ValueError("Contract appears empty after cleaning.")
    print(f"[INFO] Loaded {len(paragraphs)} paragraphs.")
    return paragraphs
