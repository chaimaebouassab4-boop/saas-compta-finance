import asyncio
from io import BytesIO

import pytest

from fastapi import HTTPException, UploadFile
from PIL import Image

from app.security.file_validation import validate_file


def make_upload(filename: str, content: bytes, mime: str):
    return UploadFile(
        filename=filename,
        file=BytesIO(content),
        headers={"content-type": mime},
    )


def test_valid_image_is_accepted():
    buffer = BytesIO()
    Image.new("RGB", (100, 100), "white").save(buffer, format="PNG")

    upload = make_upload(
        "facture.png",
        buffer.getvalue(),
        "image/png",
    )

    content = asyncio.run(validate_file(upload))

    assert content
    assert content.startswith(b"\x89PNG")


def test_empty_file_is_rejected():
    upload = make_upload(
        "facture.pdf",
        b"",
        "application/pdf",
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(validate_file(upload))

    assert error.value.status_code == 400


def test_forbidden_extension_is_rejected():
    upload = make_upload(
        "programme.exe",
        b"some content",
        "application/octet-stream",
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(validate_file(upload))

    assert error.value.status_code == 415


def test_fake_pdf_is_rejected():
    upload = make_upload(
        "facture.pdf",
        b"ceci n'est pas un pdf",
        "application/pdf",
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(validate_file(upload))

    assert error.value.status_code == 415


def test_file_too_large_is_rejected():
    content = b"A" * (10 * 1024 * 1024 + 1)

    upload = make_upload(
        "facture.txt",
        content,
        "text/plain",
    )

    with pytest.raises(HTTPException) as error:
        asyncio.run(validate_file(upload))

    assert error.value.status_code == 413