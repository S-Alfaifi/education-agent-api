from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .ai import chat_json, generate_image_b64
from .pdf_tools import pages_to_compact_text, extract_pdf_pages


def load_prompt(name: str) -> str:
    base = Path(__file__).resolve().parent.parent / "prompts"
    return (base / name).read_text(encoding="utf-8")


def analyze_summary_style(summary_examples_text: str, api_key: str | None = None) -> Dict[str, Any]:
    system = "You are an expert Arabic educational summarization analyst. Return valid JSON only."
    user = load_prompt("01_analyze_summary_style.txt").replace("{{SUMMARY_EXAMPLES_TEXT}}", summary_examples_text[:90000])
    return chat_json(system, user, api_key=api_key)


def analyze_visual_style(infographic_examples_text: str, api_key: str | None = None) -> Dict[str, Any]:
    system = "You are an expert Arabic infographic design analyst. Return valid JSON only."
    user = load_prompt("02_analyze_visual_style.txt").replace("{{INFOGRAPHIC_EXAMPLES_TEXT}}", infographic_examples_text[:90000])
    return chat_json(system, user, api_key=api_key)


def extract_subject_structure(raw_subject_text: str, api_key: str | None = None) -> Dict[str, Any]:
    system = "You are an expert Arabic curriculum analyst. Return valid JSON only."
    user = load_prompt("03_extract_subject_structure.txt").replace("{{RAW_SUBJECT_TEXT}}", raw_subject_text[:110000])
    return chat_json(system, user, api_key=api_key)


def generate_booklet_json(subject_structure: Dict[str, Any], summary_style: Dict[str, Any], api_key: str | None = None) -> Dict[str, Any]:
    system = "You are an expert Arabic educational booklet writer. Return valid JSON only."
    user = load_prompt("04_generate_booklet_json.txt") \
        .replace("{{SUBJECT_STRUCTURE_JSON}}", json.dumps(subject_structure, ensure_ascii=False)) \
        .replace("{{SUMMARY_STYLE_JSON}}", json.dumps(summary_style, ensure_ascii=False))
    return chat_json(system, user, api_key=api_key)


def generate_storyboard_json(booklet_json: Dict[str, Any], visual_style: Dict[str, Any], api_key: str | None = None) -> Dict[str, Any]:
    system = "You are an expert Arabic educational infographic storyboard designer. Return valid JSON only."
    user = load_prompt("05_generate_storyboard_json.txt") \
        .replace("{{BOOKLET_JSON}}", json.dumps(booklet_json, ensure_ascii=False)) \
        .replace("{{VISUAL_STYLE_JSON}}", json.dumps(visual_style, ensure_ascii=False))
    return chat_json(system, user, api_key=api_key)


def generate_image_prompts(storyboard: Dict[str, Any], visual_style: Dict[str, Any], api_key: str | None = None) -> Dict[str, Any]:
    system = "You convert Arabic infographic storyboard slides into exact image generation prompts. Return valid JSON only."
    user = load_prompt("06_generate_image_prompts.txt") \
        .replace("{{STORYBOARD_JSON}}", json.dumps(storyboard, ensure_ascii=False)) \
        .replace("{{VISUAL_STYLE_JSON}}", json.dumps(visual_style, ensure_ascii=False))
    return chat_json(system, user, api_key=api_key)


def generate_images_from_prompts(prompts_json: Dict[str, Any], api_key: str | None = None, max_slides: int | None = None) -> List[bytes]:
    images: List[bytes] = []
    slides = prompts_json.get("slides", [])
    if max_slides:
        slides = slides[:max_slides]
    for slide in slides:
        prompt = slide.get("image_prompt") or slide.get("prompt") or ""
        if not prompt:
            continue
        b64 = generate_image_b64(prompt, api_key=api_key, size="1536x864")
        images.append(base64.b64decode(b64))
    return images
