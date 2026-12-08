"""Yol kopyalama eklentisi - secili ogenin yolunu panoya kopyalar.

Termux'ta `termux-clipboard-set` kullanilir; yoksa hata verir.
"""

from __future__ import annotations

import shutil
import subprocess

PLUGIN = {
    "id": "clip",
    "name": "Yol Kopyala",
    "version": "1.0.0",
}


def copy_path(ctx) -> None:
    entry = ctx.entry
    if entry is None or entry.name == "..":
        ctx.error("Kopyalanacak gecerli bir oge secin")
        return
    text = str(entry.path)
    if not shutil.which("termux-clipboard-set"):
        ctx.error("termux-clipboard-set bulunamadi")
        return
    try:
        subprocess.run(["termux-clipboard-set", text], check=True, timeout=5)
        ctx.status(f"Panoya kopyalandi: {text}")
    except (OSError, subprocess.SubprocessError) as exc:
        ctx.error(str(exc))


def register(api) -> None:
    api.register_action("clip.copy_path", "Yol Kopyala", copy_path, default_keys=["w"])
    api.register_menu("Yolu panoya kopyala (secili)", copy_path)
