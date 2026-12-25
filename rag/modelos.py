"""Usa a cópia dos modelos já baixada; só acessa a internet na primeira vez."""
from huggingface_hub import snapshot_download
from huggingface_hub.errors import LocalEntryNotFoundError


def local_ou_remoto(modelo):
    try:
        return snapshot_download(modelo, local_files_only=True)
    except LocalEntryNotFoundError:
        return modelo
