from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

import pdfplumber


@dataclass(frozen=True)
class PageItem:
    page_number: int  # 1-based
    title: str
    preview: str


_QUESTION_MARKER = re.compile(r"(?m)^\s*(\d{1,3})\s*[.)]\s+")


def _normalize_preview(text: str, max_len: int = 240) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        return ""
    return cleaned[: max_len - 1] + "…" if len(cleaned) > max_len else cleaned


def extract_page_items(pdf_path: str) -> list[PageItem]:
    """
    MVP: 문항 단위 "완벽 분리" 대신, 우선 페이지 단위로 쪼갠 뒤
    각 페이지에서 문항 번호 패턴을 찾아 제목/미리보기를 만들어준다.
    """
    items: list[PageItem] = []
    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            m = _QUESTION_MARKER.search(text)
            title = f"{m.group(1)}번" if m else f"p.{idx}"
            preview = _normalize_preview(text)
            items.append(PageItem(page_number=idx, title=title, preview=preview))
    return items


def count_pages(pdf_path: str) -> int:
    with pdfplumber.open(pdf_path) as pdf:
        return len(pdf.pages)


def validate_selected_pages(selected_pages: Iterable[int], total_pages: int) -> list[int]:
    pages = sorted({int(p) for p in selected_pages})
    for p in pages:
        if p < 1 or p > total_pages:
            raise ValueError(f"Invalid page: {p}")
    return pages

