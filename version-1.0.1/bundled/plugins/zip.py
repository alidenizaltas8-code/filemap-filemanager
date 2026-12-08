"""Zip eklentisi - sikistirma ve cikarma (bundled)."""

from __future__ import annotations

import os
import zipfile
from pathlib import Path

PLUGIN = {
    "id": "zip",
    "name": "Zip Eklentisi",
    "version": "1.0.0",
}


def _enabled(ctx) -> bool:
    return bool(ctx.settings.get("enabled", True))


def _toggle(ctx) -> None:
    new_value = not _enabled(ctx)
    ctx.settings["enabled"] = new_value
    ctx.status(f"Zip eklentisi: {'acik' if new_value else 'kapali'}")


def _compress(ctx) -> None:
    if not _enabled(ctx):
        ctx.error("Zip eklentisi kapali (menuden acin)")
        return
    entry = ctx.entry
    if entry is None or entry.name == "..":
        ctx.error("Bu ogede islem yapilamaz")
        return
    current = ctx.fm.current_path
    target = current / f"{entry.name}.zip"
    if target.exists():
        ctx.error(f"Zaten var: {target.name}")
        return
    try:
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
            if entry.is_dir:
                base = entry.path.parent
                any_file = False
                for root, _dirs, files in os.walk(entry.path):
                    for fname in files:
                        full = Path(root) / fname
                        zf.write(full, full.relative_to(base))
                        any_file = True
                if not any_file:
                    zf.writestr(f"{entry.name}/", "")
            else:
                zf.write(entry.path, entry.path.name)
        ctx.status(f"Zip olusturuldu: {target.name}")
        ctx.refresh()
    except (OSError, zipfile.BadZipFile) as exc:
        ctx.error(str(exc))


def _extract(ctx) -> None:
    if not _enabled(ctx):
        ctx.error("Zip eklentisi kapali (menuden acin)")
        return
    entry = ctx.entry
    if entry is None or entry.name == ".." or entry.is_dir \
            or not entry.name.lower().endswith(".zip"):
        ctx.error(f"Zip dosyasi degil: {entry.name if entry else '?'}")
        return
    current = ctx.fm.current_path
    dest = current / entry.path.stem
    if dest.exists():
        base_name = dest.name
        i = 1
        while dest.exists():
            dest = current / f"{base_name}_{i}"
            i += 1
    try:
        dest_resolved = str(dest.resolve())
        with zipfile.ZipFile(entry.path) as zf:
            for member in zf.infolist():
                target = str((dest / member.filename).resolve())
                if target != dest_resolved and not target.startswith(dest_resolved + os.sep):
                    continue
                zf.extract(member, dest)
        ctx.status(f"Acilandi: {entry.name} -> {dest.name}/")
        ctx.refresh()
    except (OSError, zipfile.BadZipFile) as exc:
        ctx.error(str(exc))


def _menu_compress(ctx) -> None:
    _compress(ctx)
    ctx.ui._close_menu()


def _menu_extract(ctx) -> None:
    _extract(ctx)
    ctx.ui._close_menu()


def _menu_toggle(ctx) -> None:
    _toggle(ctx)


def register(api) -> None:
    api.settings().setdefault("enabled", True)
    api.register_action("zip.toggle", "Zip Eklentisi Ac/Kapa",
                        _toggle, default_keys=["z"])
    api.register_action("zip.compress", "Zip Olustur (sikistir)",
                        _compress, default_keys=["Z"])
    api.register_action("zip.extract", "Zip Ac (cikar)",
                        _extract, default_keys=["X"])
    api.register_menu("Zip olustur (secili)", _menu_compress)
    api.register_menu("Zip ac (secili)", _menu_extract)
    api.register_menu("Zip eklentisi ac/kapa", _menu_toggle)
