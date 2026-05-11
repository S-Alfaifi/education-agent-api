from __future__ import annotations

import base64
import io
import json
import os
import tempfile
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

from .docx_builder import build_summary_docx
from .pdf_tools import convert_docx_to_pdf, ensure_dir, extract_pdf_pages, merge_pngs_to_pdf, pages_to_compact_text
from .pipeline import (
    analyze_summary_style,
    analyze_visual_style,
    extract_subject_structure,
    generate_booklet_json,
    generate_storyboard_json,
    generate_image_prompts,
    generate_images_from_prompts,
)

app = FastAPI(title="Educational Summary + Infographic Agent API", version="1.0.0")


def require_api_key(x_api_key: str | None = Header(default=None)):
    expected = os.getenv("SERVICE_API_KEY")
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing x-api-key header")
    return True


def output_dir() -> Path:
    return ensure_dir(os.getenv("OUTPUT_DIR", "/tmp/education_agent_outputs"))


class SummaryPayload(BaseModel):
    booklet: Dict[str, Any]
    filename_prefix: str = "student_helper_summary"


class MergeImagesPayload(BaseModel):
    images_base64: List[str]
    filename: str = "infographic_full.pdf"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/extract-pdf", dependencies=[Depends(require_api_key)])
async def extract_pdf(
    file: UploadFile = File(...),
    render_images: bool = Form(False),
    max_pages: Optional[int] = Form(None),
):
    pdf_bytes = await file.read()
    pages = extract_pdf_pages(pdf_bytes, render_images=render_images, max_pages=max_pages)
    return {"filename": file.filename, "page_count": len(pages), "pages": pages}


@app.post("/create-summary-files", dependencies=[Depends(require_api_key)])
def create_summary_files(payload: SummaryPayload):
    run_id = str(uuid.uuid4())[:8]
    out = ensure_dir(output_dir() / run_id)
    prefix = payload.filename_prefix.replace("/", "_").replace("\\", "_")
    docx_path = build_summary_docx(payload.booklet, out / f"{prefix}.docx")
    files = [docx_path]
    try:
        pdf_path = convert_docx_to_pdf(docx_path, out)
        files.append(pdf_path)
    except Exception as exc:
        error_path = out / "PDF_CONVERSION_ERROR.txt"
        error_path.write_text(str(exc), encoding="utf-8")
        files.append(error_path)

    zip_path = out / f"{prefix}_package.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, arcname=f.name)
    return FileResponse(zip_path, media_type="application/zip", filename=zip_path.name)


@app.post("/merge-images-to-pdf", dependencies=[Depends(require_api_key)])
async def merge_images_to_pdf(
    images: List[UploadFile] = File(default=[]),
    images_base64_json: Optional[str] = Form(None),
    filename: str = Form("infographic_full.pdf"),
):
    run_id = str(uuid.uuid4())[:8]
    out = ensure_dir(output_dir() / run_id)
    img_bytes: List[bytes] = []
    if images:
        for f in images:
            img_bytes.append(await f.read())
    if images_base64_json:
        for b64 in json.loads(images_base64_json):
            img_bytes.append(base64.b64decode(b64))
    pdf_path = merge_pngs_to_pdf(img_bytes, out / filename)
    return FileResponse(pdf_path, media_type="application/pdf", filename=pdf_path.name)


@app.post("/run-full-pipeline", dependencies=[Depends(require_api_key)])
async def run_full_pipeline(
    raw_subject: UploadFile = File(...),
    summary_examples: List[UploadFile] = File(default=[]),
    infographic_examples: List[UploadFile] = File(default=[]),
    summary_example_1: Optional[UploadFile] = File(default=None),
    summary_example_2: Optional[UploadFile] = File(default=None),
    infographic_example_1: Optional[UploadFile] = File(default=None),
    infographic_example_2: Optional[UploadFile] = File(default=None),
    generate_images: bool = Form(False),
    max_infographic_slides: Optional[int] = Form(None),
    openai_api_key: Optional[str] = Form(None),
):
    """
    Full cloud-friendly endpoint for n8n:
    - PDF extraction
    - style analysis
    - subject extraction
    - booklet JSON generation
    - DOCX + PDF creation
    - storyboard + image prompts
    - optional image generation and infographic PDF merge
    Returns a ZIP package.
    """
    run_id = str(uuid.uuid4())[:8]
    out = ensure_dir(output_dir() / run_id)

    raw_pages = extract_pdf_pages(await raw_subject.read(), render_images=False)
    raw_text = pages_to_compact_text(raw_pages, max_chars=110000)

    if summary_example_1 is not None:
        summary_examples.append(summary_example_1)
    if summary_example_2 is not None:
        summary_examples.append(summary_example_2)
    if infographic_example_1 is not None:
        infographic_examples.append(infographic_example_1)
    if infographic_example_2 is not None:
        infographic_examples.append(infographic_example_2)

    summary_texts: List[str] = []
    for f in summary_examples:
        pages = extract_pdf_pages(await f.read(), render_images=False, max_pages=40)
        summary_texts.append(f"\n\n### SUMMARY EXAMPLE: {f.filename}\n" + pages_to_compact_text(pages, max_chars=45000))
    summary_examples_text = "\n".join(summary_texts) or "No summary examples provided. Use the default student-helper style."

    infographic_texts: List[str] = []
    for f in infographic_examples:
        pages = extract_pdf_pages(await f.read(), render_images=False, max_pages=40)
        infographic_texts.append(f"\n\n### INFOGRAPHIC EXAMPLE: {f.filename}\n" + pages_to_compact_text(pages, max_chars=45000))
    infographic_examples_text = "\n".join(infographic_texts) or "No infographic examples provided. Use default clean Arabic educational infographic style."

    summary_style = analyze_summary_style(summary_examples_text, api_key=openai_api_key)
    visual_style = analyze_visual_style(infographic_examples_text, api_key=openai_api_key)
    subject_structure = extract_subject_structure(raw_text, api_key=openai_api_key)
    booklet_json = generate_booklet_json(subject_structure, summary_style, api_key=openai_api_key)
    storyboard_json = generate_storyboard_json(booklet_json, visual_style, api_key=openai_api_key)
    prompts_json = generate_image_prompts(storyboard_json, visual_style, api_key=openai_api_key)

    (out / "summary_style.json").write_text(json.dumps(summary_style, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "visual_style.json").write_text(json.dumps(visual_style, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "subject_structure.json").write_text(json.dumps(subject_structure, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "booklet.json").write_text(json.dumps(booklet_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "storyboard.json").write_text(json.dumps(storyboard_json, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "infographic_prompts.json").write_text(json.dumps(prompts_json, ensure_ascii=False, indent=2), encoding="utf-8")

    docx_path = build_summary_docx(booklet_json, out / "summary_booklet.docx")
    files: List[Path] = [docx_path]
    try:
        files.append(convert_docx_to_pdf(docx_path, out))
    except Exception as exc:
        err = out / "PDF_CONVERSION_ERROR.txt"
        err.write_text(str(exc), encoding="utf-8")
        files.append(err)

    if generate_images:
        images = generate_images_from_prompts(prompts_json, api_key=openai_api_key, max_slides=max_infographic_slides)
        page_dir = ensure_dir(out / "infographic_pages")
        saved: List[bytes] = []
        for i, b in enumerate(images, 1):
            p = page_dir / f"slide_{i:02d}.png"
            p.write_bytes(b)
            files.append(p)
            saved.append(b)
        if saved:
            files.append(merge_pngs_to_pdf(saved, out / "infographic_full.pdf"))

    for f in [out / "summary_style.json", out / "visual_style.json", out / "subject_structure.json", out / "booklet.json", out / "storyboard.json", out / "infographic_prompts.json"]:
        files.append(f)

    zip_path = out / "education_agent_output_package.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            if f.exists():
                z.write(f, arcname=f.relative_to(out) if f.is_relative_to(out) else f.name)
    return FileResponse(zip_path, media_type="application/zip", filename=zip_path.name)
