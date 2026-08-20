"""Certificate PDF rendering: Jinja2 HTML template -> WeasyPrint -> PDF file.

Imported only from Celery tasks (never from the request path) — WeasyPrint
renders are CPU-bound and take real wall-clock time, which has no place
blocking an API request/response cycle.
"""

from __future__ import annotations

import base64
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from app.core.config import get_settings

settings = get_settings()

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(loader=FileSystemLoader(str(_TEMPLATES_DIR)), autoescape=True)


def generate_certificate_pdf(
    *,
    certificate_id: str,
    organization_name: str,
    recipient_name: str,
    certificate_title: str,
    description: str | None,
    issue_date: date,
    expiry_date: date | None,
    status: str,
    qr_code_path: Path,
) -> Path:
    # Imported lazily: WeasyPrint dlopen's Pango/Cairo/GDK-Pixbuf at import
    # time, which are only present in the Linux Docker image, not on a bare
    # Windows dev machine. Deferring the import here lets everything else
    # (including the full test suite) run outside Docker; only an actual PDF
    # render requires those native libraries.
    from weasyprint import HTML

    template = _env.get_template("certificate.html.j2")
    qr_code_base64 = base64.b64encode(qr_code_path.read_bytes()).decode("ascii")

    html_content = template.render(
        certificate_id=certificate_id,
        organization_name=organization_name,
        recipient_name=recipient_name,
        certificate_title=certificate_title,
        description=description,
        issue_date=issue_date.isoformat(),
        expiry_date=expiry_date.isoformat() if expiry_date else None,
        status=status,
        qr_code_base64=qr_code_base64,
    )

    storage_dir = Path(settings.STORAGE_DIR) / settings.PDF_SUBDIR
    storage_dir.mkdir(parents=True, exist_ok=True)
    output_path = storage_dir / f"{certificate_id}.pdf"

    HTML(string=html_content).write_pdf(str(output_path))
    return output_path
