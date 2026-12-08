"""SHA-256 ozet eklentisi - secili dosyanin hash'ini hesaplar."""

from __future__ import annotations

import hashlib

PLUGIN = {
    "id": "hash",
    "name": "SHA-256 Ozeti",
    "version": "1.0.0",
}

_CHUNK = 1 << 20


def show(ctx) -> None:
    entry = ctx.entry
    if entry is None or entry.name == ".." or entry.is_dir:
        ctx.error("Hash icin bir dosya secin")
        return
    digest = hashlib.sha256()
    try:
        with open(entry.path, "rb") as handle:
            for chunk in iter(lambda: handle.read(_CHUNK), b""):
                digest.update(chunk)
    except OSError as exc:
        ctx.error(str(exc))
        return
    ctx.status(f"SHA-256 {entry.name}: {digest.hexdigest()}")


def register(api) -> None:
    api.register_action("hash.sha256", "SHA-256 Ozeti", show, default_keys=["y"])
    api.register_menu("SHA-256 ozeti (secili)", show)
