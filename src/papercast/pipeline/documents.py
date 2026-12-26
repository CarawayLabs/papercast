import hashlib
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

import fitz
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from papercast.config import Settings
from papercast.db.models import EpisodeJob, JobSource, Source
from papercast.providers.storage import Storage

ARXIV_ID = re.compile(r"^\d{4}\.\d{4,5}(?:v\d+)?$")
ARXIV_ATOM = "http://www.w3.org/2005/Atom"


class SourceUnreadableError(RuntimeError):
    pass


@dataclass(frozen=True)
class ExtractedDocument:
    source_id: str
    arxiv_id: str
    title: str
    pages: list[str]

    @property
    def text(self) -> str:
        return "\n\n".join(f"[Page {index + 1}]\n{page}" for index, page in enumerate(self.pages))


def _arxiv_metadata(client: httpx.Client, arxiv_id: str) -> str:
    response = client.get("https://export.arxiv.org/api/query", params={"id_list": arxiv_id})
    response.raise_for_status()
    root = ET.fromstring(response.content)  # noqa: S314 - bounded official arXiv Atom response
    title = root.findtext(f"{{{ARXIV_ATOM}}}entry/{{{ARXIV_ATOM}}}title")
    return " ".join(title.split()) if title else f"arXiv {arxiv_id}"


def _download_pdf(client: httpx.Client, arxiv_id: str, limit: int) -> bytes:
    with client.stream("GET", f"https://export.arxiv.org/pdf/{arxiv_id}") as response:
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "pdf" not in content_type.lower():
            raise SourceUnreadableError("arXiv did not return a PDF")
        chunks: list[bytes] = []
        size = 0
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > limit:
                raise SourceUnreadableError("PDF exceeds the configured size limit")
            chunks.append(chunk)
    pdf = b"".join(chunks)
    if not pdf.startswith(b"%PDF-"):
        raise SourceUnreadableError("downloaded file is not a valid PDF")
    return pdf


def _extract_pages(pdf: bytes, page_limit: int) -> list[str]:
    try:
        document = fitz.open(stream=pdf, filetype="pdf")
    except fitz.FileDataError as exc:
        raise SourceUnreadableError("PDF could not be opened") from exc
    try:
        if document.needs_pass:
            raise SourceUnreadableError("password-protected PDFs are unsupported")
        if document.page_count > page_limit:
            raise SourceUnreadableError("PDF exceeds the configured page limit")
        pages = [" ".join(page.get_text("text").split()) for page in document]
    finally:
        document.close()
    if len("".join(pages)) < 200:
        raise SourceUnreadableError("PDF has insufficient extractable text")
    return pages


def acquire_and_extract(
    db: Session, job: EpisodeJob, storage: Storage, settings: Settings
) -> list[ExtractedDocument]:
    links = db.scalars(
        select(JobSource).where(JobSource.job_id == job.id).order_by(JobSource.ordinal)
    ).all()
    if not links:
        return []
    documents: list[ExtractedDocument] = []
    headers = {"User-Agent": "Papercast local development/0.1 (mailto:local@localhost)"}
    timeout = httpx.Timeout(45.0, connect=10.0)
    with httpx.Client(headers=headers, timeout=timeout, follow_redirects=False) as client:
        for link in links:
            source = db.get(Source, link.source_id)
            if source is None or not source.arxiv_id or not ARXIV_ID.fullmatch(source.arxiv_id):
                raise SourceUnreadableError("only valid arXiv identifiers are supported")
            title = _arxiv_metadata(client, source.arxiv_id)
            pdf = _download_pdf(client, source.arxiv_id, settings.max_upload_bytes)
            pages = _extract_pages(pdf, settings.max_total_pages)
            key = f"users/{job.owner_id}/sources/{source.id}/original.pdf"
            storage.put(key, pdf, "application/pdf")
            source.title = title
            source.object_key = key
            source.checksum = hashlib.sha256(pdf).hexdigest()
            source.mime_type = "application/pdf"
            source.byte_size = len(pdf)
            source.page_count = len(pages)
            source.warnings = []
            documents.append(ExtractedDocument(source.id, source.arxiv_id, title, pages))
        db.commit()
    return documents
