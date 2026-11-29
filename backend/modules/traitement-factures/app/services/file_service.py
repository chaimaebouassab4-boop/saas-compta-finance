
import hashlib
import os
from pathlib import Path
from uuid import uuid4


# Dossier privé de stockage
STORAGE_PATH = Path(
    os.getenv("STORAGE_PATH", "./storage")
).resolve()


def save_file(content: bytes) -> dict:
    """
    Enregistre un PDF dans le stockage privé.

    Génère :
    - Un nom unique
    - Un identifiant
    - Une empreinte SHA-256
    - La taille du fichier
    """

    if not content:
        raise ValueError("Impossible de stocker un fichier vide")

    # Créer le dossier s'il n'existe pas
    STORAGE_PATH.mkdir(parents=True, exist_ok=True)

    # Générer un identifiant unique
    file_id = str(uuid4())

    filename = f"{file_id}.pdf"

    destination = STORAGE_PATH / filename

    # Calculer l'empreinte SHA-256
    file_hash = hashlib.sha256(content).hexdigest()

    try:
        # Mode xb : création exclusive, sans écrasement
        with destination.open("xb") as file:
            file.write(content)

    except OSError as error:
        # Nettoyage si une écriture partielle a échoué
        if destination.exists():
            destination.unlink(missing_ok=True)

        raise RuntimeError(
            "Erreur lors de l'enregistrement du fichier"
        ) from error

    return {
        "file_id": file_id,
        "filename": filename,
        "storage_path": str(destination),
        "file_hash": file_hash,
        "file_size": len(content)
    }


def get_file_path(filename: str) -> Path:
    """
    Retrouve un fichier sans autoriser
    l'accès à un autre emplacement du système.
    """

    if not filename or Path(filename).name != filename:
        raise ValueError("Nom de fichier invalide")

    if not filename.endswith(".pdf"):
        raise ValueError("Format de fichier invalide")

    destination = (STORAGE_PATH / filename).resolve()

    if destination.parent != STORAGE_PATH:
        raise ValueError("Chemin de fichier non autorisé")

    if not destination.is_file():
        raise FileNotFoundError("Document introuvable")

    return destination
