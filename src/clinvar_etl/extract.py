"""Extract: download the ClinVar file (with checksum verification) and read it in chunks."""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Iterator
from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import COLUMN_MAP, NA_VALUES

log = logging.getLogger(__name__)


class ChecksumError(RuntimeError):
    """Downloaded file does not match the checksum NCBI publishes."""


def _session() -> requests.Session:
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504], allowed_methods=["GET"])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def _md5(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download_clinvar(url: str, dest_dir: Path, force: bool = False) -> Path:
    """Download the ClinVar file into dest_dir and verify it against NCBI's .md5 file.

    Skips the download if a verified copy already exists (unless force=True).
    Writes to a .part file first so a crashed download never looks complete.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / url.rsplit("/", 1)[-1]
    session = _session()

    expected = session.get(url + ".md5", timeout=30)
    expected.raise_for_status()
    expected_md5 = expected.text.split()[0].strip().lower()

    if dest.exists() and not force and _md5(dest) == expected_md5:
        log.info("Verified copy already present at %s, skipping download", dest)
        return dest

    tmp = dest.with_suffix(dest.suffix + ".part")
    log.info("Downloading %s", url)
    with session.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with tmp.open("wb") as fh:
            for block in resp.iter_content(chunk_size=1024 * 1024):
                fh.write(block)

    actual_md5 = _md5(tmp)
    if actual_md5 != expected_md5:
        tmp.unlink(missing_ok=True)
        raise ChecksumError(f"MD5 mismatch for {url}: expected {expected_md5}, got {actual_md5}")

    tmp.replace(dest)
    log.info("Downloaded and verified %s (%.1f MB)", dest, dest.stat().st_size / 1e6)
    return dest


def iter_chunks(path: Path, chunk_size: int, limit: int | None = None) -> Iterator[pd.DataFrame]:
    """Yield the source file in chunks of raw string columns.

    Reading in chunks keeps memory flat: the full ClinVar file is several GB
    uncompressed. Everything is read as text; typing happens in transform.
    """
    reader = pd.read_csv(
        path,
        sep="\t",
        dtype=str,
        usecols=lambda col: col in COLUMN_MAP,
        na_values=NA_VALUES,
        keep_default_na=False,
        chunksize=chunk_size,
        nrows=limit,
        compression="infer",
    )
    yield from reader
