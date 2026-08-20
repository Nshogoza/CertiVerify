"""QR code generation for certificate verification links."""

from __future__ import annotations

from pathlib import Path

import qrcode
from qrcode.image.pil import PilImage

from app.core.config import get_settings

settings = get_settings()


def build_verification_url(*, certificate_id: str, verification_token: str) -> str:
    return f"{settings.FRONTEND_URL}/verify/{certificate_id}?token={verification_token}"


def generate_qr_code(*, certificate_id: str, verification_token: str) -> Path:
    """Generates a PNG QR code encoding the verification URL and returns the
    path it was written to (relative paths are stored on the model; absolute
    paths are only used for filesystem I/O)."""
    url = build_verification_url(certificate_id=certificate_id, verification_token=verification_token)

    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    image: PilImage = qr.make_image(fill_color="black", back_color="white")

    storage_dir = Path(settings.STORAGE_DIR) / settings.QR_CODE_SUBDIR
    storage_dir.mkdir(parents=True, exist_ok=True)

    file_path = storage_dir / f"{certificate_id}.png"
    image.save(file_path)
    return file_path
