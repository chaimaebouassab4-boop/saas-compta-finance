import hashlib
import os
from pathlib import Path
from uuid import uuid4


STORAGE_PATH = Path(
    os.getenv("STORAGE_PATH", "./storage")
).resolve()


def save_file(content: bytes, extension: str) -> dict:
    if not content:
        raise ValueError("Fichier vide.")

    extension = extension.lower()

    if not extension.startswith(".") or len(extension) > 10:
        raise ValueError("Extension invalide.")

    STORAGE_PATH.mkdir(parents=True, exist_ok=True)

    file_id = str(uuid4())
    stored_filename = f"{file_id}{extension}"
    destination = STORAGE_PATH / stored_filename

    try:
        with destination.open("xb") as output:
            output.write(content)
    except OSError as exc:
        destination.unlink(missing_ok=True)
        raise RuntimeError(
            "Erreur lors de l'enregistrement du fichier."
        ) from exc

    return {
        "file_id": file_id,
        "filename": stored_filename,
        "storage_path": str(destination),
        "file_hash": hashlib.sha256(content).hexdigest(),
        "file_size": len(content),
    }


def delete_file(storage_path: str) -> None:
    path = Path(storage_path).resolve()

    if path.parent != STORAGE_PATH:
        raise ValueError("Suppression hors du stockage autorisé.")

    path.unlink(missing_ok=True)


def get_file_path(filename: str) -> Path:
    if not filename or Path(filename).name != filename:
        raise ValueError("Nom de fichier invalide.")

    destination = (STORAGE_PATH / filename).resolve()

    if destination.parent != STORAGE_PATH:
        raise ValueError("Chemin non autorisé.")

    if not destination.is_file():
        raise FileNotFoundError("Document introuvable.")

    return destination