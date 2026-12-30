"""
SHA-256 evidence fingerprinting.

Files are streamed in 64 KB chunks to handle large evidence files
without loading them entirely into memory.
"""
import hashlib


def compute_sha256(file_path: str) -> str:
    """
    Compute SHA-256 hex digest of a file at file_path.
    Streams in 64 KB chunks — safe for files up to several GB.
    """
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def compute_sha256_bytes(data: bytes) -> str:
    """Compute SHA-256 hex digest of an in-memory bytes object."""
    return hashlib.sha256(data).hexdigest()
