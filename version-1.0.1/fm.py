"""Dosya yoneticisi is mantigi: gezinme, dosya/dizin islemleri."""

from __future__ import annotations

import os
import shutil
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


@dataclass
class Entry:
    """Tek bir dosya/dizin kaydi."""

    name: str
    path: Path
    is_dir: bool
    size: int
    mtime: float
    mode: int
    executable: bool = False

    @classmethod
    def from_path(cls, path: Path) -> "Entry":
        st = path.stat()
        return cls(
            name=path.name,
            path=path,
            is_dir=path.is_dir(),
            size=st.st_size,
            mtime=st.st_mtime,
            mode=st.st_mode,
            executable=bool(st.st_mode & stat.S_IXUSR),
        )


class FileManager:
    """Dosya sistemi islemlerini yoneten merkezi sinif."""

    def __init__(self, start_path: Path | None = None) -> None:
        self.current_path: Path = (start_path or Path.cwd()).resolve()
        self._status: str = ""
        self._error: str = ""
        self._sort_key: str = "name"
        self._reverse: bool = False
        self._on_change: list[Callable[[], None]] = []
        self._confirm_delete: bool = True
        self._key_bindings: dict[str, list[str]] = {}

    # ------------------------------------------------------------------ status
    @property
    def status(self) -> str:
        return self._status

    @property
    def error(self) -> str:
        return self._error

    def set_status(self, message: str) -> None:
        self._status = message
        self._error = ""

    def set_error(self, message: str) -> None:
        self._error = message
        self._status = ""

    def clear_messages(self) -> None:
        self._status = ""
        self._error = ""

    # ------------------------------------------------------------- ayarlar
    def config_confirm_delete(self) -> bool:
        return self._confirm_delete

    def config_set_confirm(self, value: bool) -> None:
        self._confirm_delete = value

    # ------------------------------------------------------------- tus atama
    def config_get_key_bindings(self) -> dict[str, list[str]]:
        return self._key_bindings

    def config_set_key_bindings(self, bindings: dict[str, list[str]]) -> None:
        self._key_bindings = dict(bindings)

    def config_set_key_binding(self, action: str, keys: list[str]) -> None:
        self._key_bindings[action] = list(keys)

    def config_reset_key_bindings(self) -> None:
        self._key_bindings = {}

    # ---------------------------------------------------------------- callbacks
    def on_change(self, callback: Callable[[], None]) -> None:
        self._on_change.append(callback)

    def _notify(self) -> None:
        for cb in self._on_change:
            cb()

    # ---------------------------------------------------------------- navigation
    def list_dir(self, path: Path | None = None) -> list[Entry]:
        target = path or self.current_path
        try:
            names = os.listdir(target)
        except OSError as exc:
            self.set_error(str(exc))
            return []
        entries = [Entry.from_path(target / p) for p in names]
        entries.sort(key=lambda e: (not e.is_dir, getattr(e, self._sort_key).lower()
                                    if self._sort_key == "name" else getattr(e, self._sort_key)),
                     reverse=self._reverse)
        if target.parent != target:
            parent = Entry(
                name="..",
                path=target.parent,
                is_dir=True,
                size=0,
                mtime=0,
                mode=0,
                executable=False,
            )
            entries.insert(0, parent)
        return entries

    def enter(self, entry: Entry) -> bool:
        if not entry.is_dir:
            return False
        try:
            self.current_path = entry.path.resolve()
            self.clear_messages()
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def go_parent(self) -> bool:
        parent = self.current_path.parent
        if parent == self.current_path:
            return False
        try:
            self.current_path = parent.resolve()
            self.clear_messages()
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def set_sort(self, key: str) -> None:
        if key not in {"name", "size", "mtime"}:
            return
        if self._sort_key == key:
            self._reverse = not self._reverse
        else:
            self._sort_key = key
            self._reverse = False
        self._notify()

    # ---------------------------------------------------------------- operations
    def create_dir(self, name: str) -> bool:
        target = self.current_path / name
        try:
            target.mkdir(parents=False, exist_ok=False)
            self.set_status(f"Dizin olusturuldu: {name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def create_file(self, name: str) -> bool:
        target = self.current_path / name
        try:
            target.touch(exist_ok=False)
            self.set_status(f"Dosya olusturuldu: {name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def delete(self, entry: Entry) -> bool:
        try:
            if entry.is_dir:
                shutil.rmtree(entry.path)
            else:
                entry.path.unlink()
            self.set_status(f"Silindi: {entry.name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def rename(self, entry: Entry, new_name: str) -> bool:
        target = entry.path.parent / new_name
        try:
            entry.path.rename(target)
            self.set_status(f"Yeniden adlandirildi: {entry.name} -> {new_name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def copy(self, entry: Entry, dest_dir: Path | None = None) -> bool:
        dest = (dest_dir or self.current_path) / entry.name
        try:
            if entry.is_dir:
                shutil.copytree(entry.path, dest)
            else:
                shutil.copy2(entry.path, dest)
            self.set_status(f"Kopyalandi: {entry.name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def move(self, entry: Entry, dest_dir: Path | None = None) -> bool:
        dest = (dest_dir or self.current_path) / entry.name
        try:
            shutil.move(str(entry.path), str(dest))
            self.set_status(f"Tasindi: {entry.name}")
            self._notify()
            return True
        except OSError as exc:
            self.set_error(str(exc))
            return False

    def open_file(self, entry: Entry) -> bool:
        if entry.is_dir:
            return self.enter(entry)
        try:
            os.startfile(str(entry.path))  # type: ignore[attr-defined]
        except AttributeError:
            import subprocess
            try:
                subprocess.Popen(["xdg-open", str(entry.path)])
            except (FileNotFoundError, OSError) as exc:
                self.set_error(str(exc))
                return False
        self.set_status(f"Acildi: {entry.name}")
        return True

    def human_size(self, size: int) -> str:
        for unit in ("B", "KB", "MB", "GB", "TB"):
            if size < 1024:
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} {unit}"
            size /= 1024
        return f"{size:.1f} PB"
