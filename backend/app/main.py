from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PyPDF2 import PdfReader, PdfWriter

from .pdf_extract import extract_page_items, validate_selected_pages
from .storage import get_storage_paths, new_id


BACKEND_DIR = Path(__file__).resolve().parents[1]  # /workspace/backend
WORKSPACE_DIR = BACKEND_DIR.parent  # /workspace
DATA_DIR = Path(os.environ.get("ZEROTYPING_DATA_DIR", str(WORKSPACE_DIR / ".data")))
STORAGE = get_storage_paths(DATA_DIR)

app = FastAPI(title="Zerotyping", version="0.1.0")


class UploadResponse(BaseModel):
    file_id: str
    filename: str
    pages: int


class PageItemOut(BaseModel):
    page_number: int
    title: str
    preview: str


class ExtractResponse(BaseModel):
    file_id: str
    pages: int
    items: list[PageItemOut]


class GenerateRequest(BaseModel):
    file_id: str
    selected_pages: list[int] = Field(min_length=1)
    output_name: str | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    index_path = WORKSPACE_DIR / "web" / "index.html"
    if index_path.exists():
        return HTMLResponse(index_path.read_text(encoding="utf-8"))
    return HTMLResponse("<h1>Zerotyping</h1><p>Missing web/index.html</p>", status_code=500)


app.mount("/static", StaticFiles(directory=str(WORKSPACE_DIR / "web")), name="static")


@app.post("/api/upload", response_model=UploadResponse)
async def upload_pdf(file: Annotated[UploadFile, File(...)]) -> UploadResponse:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="PDF 파일만 업로드할 수 있어요.")

    file_id = new_id()
    dest = STORAGE.uploads / f"{file_id}.pdf"
    contents = await file.read()
    dest.write_bytes(contents)

    try:
        pages = len(PdfReader(str(dest)).pages)
    except Exception as e:  # noqa: BLE001
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"PDF를 읽을 수 없어요: {e}") from e

    return UploadResponse(file_id=file_id, filename=file.filename, pages=pages)


@app.get("/api/extract/{file_id}", response_model=ExtractResponse)
def extract(file_id: str) -> ExtractResponse:
    pdf_path = STORAGE.uploads / f"{file_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="업로드된 파일을 찾을 수 없어요.")

    try:
        pages = len(PdfReader(str(pdf_path)).pages)
        items = extract_page_items(str(pdf_path))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"추출 중 오류: {e}") from e

    return ExtractResponse(
        file_id=file_id,
        pages=pages,
        items=[PageItemOut(page_number=i.page_number, title=i.title, preview=i.preview) for i in items],
    )


@app.post("/api/generate")
def generate(req: GenerateRequest) -> FileResponse:
    pdf_path = STORAGE.uploads / f"{req.file_id}.pdf"
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="업로드된 파일을 찾을 수 없어요.")

    try:
        reader = PdfReader(str(pdf_path))
        total_pages = len(reader.pages)
        pages = validate_selected_pages(req.selected_pages, total_pages=total_pages)
        writer = PdfWriter()
        for p in pages:
            writer.add_page(reader.pages[p - 1])

        out_id = new_id()
        safe_name = (req.output_name or "zerotyping").strip() or "zerotyping"
        safe_name = "".join(ch for ch in safe_name if ch.isalnum() or ch in ("-", "_"))[:80] or "zerotyping"
        out_path = STORAGE.generated / f"{safe_name}-{out_id}.pdf"
        with out_path.open("wb") as f:
            writer.write(f)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"PDF 생성 중 오류: {e}") from e

    return FileResponse(
        path=str(out_path),
        media_type="application/pdf",
        filename=out_path.name,
    )


@app.get("/api/download/{name}")
def download(name: str) -> FileResponse:
    # optional convenience endpoint if needed later
    path = STORAGE.generated / name
    if not path.exists():
        raise HTTPException(status_code=404, detail="생성된 파일을 찾을 수 없어요.")
    return FileResponse(path=str(path), media_type="application/pdf", filename=path.name)

