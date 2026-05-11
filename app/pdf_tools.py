from __future__ import annotations

import base64
import io
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Iterable, List, Dict, Any

import fitz  # PyMuPDF
from PIL import Image


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def extract_pdf_pages(pdf_bytes: bytes, render_images: bool = False, max_pages: int | None = None) -> List[Dict[str, Any]]:
    """Extract text from a PDF and optionally render each page as PNG base64."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages: List[Dict[str, Any]] = []
    page_count = min(doc.page_count, max_pages or doc.page_count)

    for idx in range(page_count):
        page = doc.load_page(idx)
        item: Dict[str, Any] = {
            "page": idx + 1,
            "text": page.get_text("text").strip(),
        }
        if render_images:
            pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
            item["image_png_base64"] = base64.b64encode(pix.tobytes("png")).decode("utf-8")
        pages.append(item)
    return pages


def pages_to_compact_text(pages: List[Dict[str, Any]], max_chars: int = 90000) -> str:
    chunks: list[str] = []
    total = 0
    for p in pages:
        txt = f"\n\n--- PAGE {p.get('page')} ---\n{p.get('text','')}"
        if total + len(txt) > max_chars:
            break
        chunks.append(txt)
        total += len(txt)
    return "".join(chunks).strip()


def convert_docx_to_pdf(docx_path: str | Path, output_dir: str | Path) -> Path:
    """Convert DOCX to PDF using LibreOffice headless."""
    docx_path = Path(docx_path)
    output_dir = ensure_dir(output_dir)
    cmd = [
        "libreoffice",
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(output_dir),
        str(docx_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    expected = output_dir / (docx_path.stem + ".pdf")
    if result.returncode != 0 or not expected.exists():
        raise RuntimeError(
            "LibreOffice PDF conversion failed.\n"
            f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        )
    return expected


def merge_pngs_to_pdf(image_bytes_list: Iterable[bytes], out_path: str | Path) -> Path:
    images: list[Image.Image] = []
    for b in image_bytes_list:
        img = Image.open(io.BytesIO(b)).convert("RGB")
        images.append(img)
    if not images:
        raise ValueError("No images were provided for PDF merge.")
    out_path = Path(out_path)
    ensure_dir(out_path.parent)
    first, rest = images[0], images[1:]
    first.save(out_path, save_all=True, append_images=rest)
    for img in images:
        img.close()
    return out_path
