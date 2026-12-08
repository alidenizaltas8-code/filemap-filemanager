"""Eklenti yukleyici: kesif, yukleme, kayit defteri ve eklenti API'si."""

from __future__ import annotations

import importlib.util
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable


@dataclass
class ActionSpec:
    """Bir eklentinin kaydettirdigi calistirilabilir eylem."""

    id: str
    label: str
    callback: Callable[["Context"], None]
    plugin_id: str
    default_keys: list[str] = field(default_factory=list)


@dataclass
class MenuSpec:
    """Ayar menuesine eklenecek eklenti ogesi."""

    label: str
    callback: Callable[["Context"], None]
    plugin_id: str


@dataclass
class SubmenuSpec:
    """Eklentinin kendi alt menusu; saglayici oge listesi dondurur."""

    label: str
    provider: Callable[["Context"], list[tuple[str, Callable[["Context"], None]]]]
    plugin_id: str


@dataclass
class OpenerSpec:
    """Uzantiya gore dosya acici."""

    extensions: set[str]
    callback: Callable[["Context"], None]
    plugin_id: str


@dataclass
class PluginInfo:
    """Yuklenmis ya da kesfedilmis bir eklentinin durumu."""

    id: str
    name: str
    version: str
    enabled: bool
    path: Path
    loaded: bool = False
    error: str = ""


@dataclass
class Context:
    """Eklenti geri cagrilarina gecen baglam."""

    fm: Any
    ui: Any
    entry: Any | None
    entries: list
    settings: dict
    plugin_id: str

    def status(self, message: str) -> None:
        self.fm.set_status(message)

    def error(self, message: str) -> None:
        self.fm.set_error(message)

    def refresh(self) -> None:
        self.fm._notify()

    def prompt(self, title: str, callback: Callable[[str], None]) -> None:
        self.ui._prompt(title, callback)

    def ask(self, title: str, callback: Callable[[str], None]) -> None:
        self.ui._prompt(title, callback)

    def pick(self, title: str, options: list[str],
             on_select: Callable[[str], None],
             actions: list[str] | None = None) -> None:
        self.ui._prompt_list(title, options, 0, on_select, actions=actions)

    def confirm(self, title: str, callback: Callable[[str], None]) -> None:
        self.ui._confirm(title, callback)


class PluginAPI:
    """Her eklentiye verilen kayit arayuzu."""

    def __init__(self, manager: "PluginManager", plugin_id: str,
                 meta: dict | None = None) -> None:
        self._manager = manager
        self.plugin_id = plugin_id
        self.meta = meta or {}

    def register_action(self, action_id: str, label: str,
                        callback: Callable[[Context], None],
                        default_keys: list[str] | None = None) -> None:
        self._manager._register_action(self.plugin_id, action_id, label,
                                       callback, default_keys or [])

    def register_menu(self, label: str,
                      callback: Callable[[Context], None]) -> None:
        self._manager._register_menu(self.plugin_id, label, callback)

    def register_submenu(
        self, label: str,
        provider: Callable[[Context], list[tuple[str, Callable[[Context], None]]]],
    ) -> None:
        self._manager._register_submenu(self.plugin_id, label, provider)

    def register_opener(self, extensions: list[str],
                        callback: Callable[[Context], None]) -> None:
        self._manager._register_opener(self.plugin_id, extensions, callback)

    def settings(self) -> dict:
        return self._manager.settings(self.plugin_id)


class PluginManager:
    """Eklentileri kesfeder, yukler ve kayit defterini tutar."""

    def __init__(self, cfg, dirs: list[str | Path],
                 enabled: bool = True) -> None:
        self.cfg = cfg
        self.dirs = [Path(d).expanduser() for d in dirs if d]
        self.enabled = enabled
        self._candidates: list[tuple[str, Path, bool]] = []
        self._actions: list[ActionSpec] = []
        self._menus: list[MenuSpec] = []
        self._submenus: list[SubmenuSpec] = []
        self._openers: list[OpenerSpec] = []
        self._apis: dict[str, PluginAPI] = {}
        self.plugins_info: dict[str, PluginInfo] = {}
        self.discover()

    # ------------------------------------------------------------- config
    def _cfg(self):
        return self.cfg.config

    def is_enabled(self, plugin_id: str) -> bool:
        return bool(self._cfg().plugins.get(plugin_id, True))

    def set_enabled(self, plugin_id: str, value: bool) -> None:
        self._cfg().plugins[plugin_id] = bool(value)
        self.cfg.save()

    def settings(self, plugin_id: str) -> dict:
        store = self._cfg().plugin_settings
        return store.setdefault(plugin_id, {})

    # ------------------------------------------------------------- discover
    def discover(self) -> None:
        seen: set[str] = set()
        candidates: list[tuple[str, Path, bool]] = []
        for directory in self.dirs:
            if not directory.is_dir():
                continue
            try:
                entries = sorted(directory.iterdir())
            except OSError:
                continue
            for item in entries:
                if item.name.startswith(".") or item.name.startswith("__"):
                    continue
                if item.is_file() and item.suffix == ".py":
                    pid = item.stem
                    if pid in seen:
                        continue
                    seen.add(pid)
                    candidates.append((pid, item, False))
                elif item.is_dir() and (item / "__init__.py").exists():
                    pid = item.name
                    if pid in seen:
                        continue
                    seen.add(pid)
                    candidates.append((pid, item / "__init__.py", True))
        self._candidates = candidates

    def plugins(self) -> list[PluginInfo]:
        return list(self.plugins_info.values())

    # ------------------------------------------------------------- load
    def _reset_registry(self) -> None:
        self._actions = []
        self._menus = []
        self._submenus = []
        self._openers = []
        self._apis = {}

    def load_all(self) -> None:
        self._reset_registry()
        self.plugins_info = {}
        for pid, path, is_pkg in self._candidates:
            info = PluginInfo(
                id=pid,
                name=pid,
                version="",
                enabled=self.is_enabled(pid),
                path=path,
            )
            self.plugins_info[pid] = info
            if not self.enabled or not info.enabled:
                continue
            self._load_one(info, is_pkg)

    def reload(self) -> None:
        self.load_all()

    def _load_one(self, info: PluginInfo, is_pkg: bool) -> None:
        try:
            module = self._import_module(info.id, info.path, is_pkg)
            meta = getattr(module, "PLUGIN", {}) or {}
            info.name = str(meta.get("name", info.id))
            info.version = str(meta.get("version", ""))
            register = getattr(module, "register", None)
            if not callable(register):
                raise RuntimeError("register(api) fonksiyonu bulunamadi")
            api = PluginAPI(self, info.id, meta)
            self._apis[info.id] = api
            register(api)
            info.loaded = True
        except Exception as exc:  # noqa: BLE001 - hata izolasyonu
            info.loaded = False
            info.error = f"{type(exc).__name__}: {exc}"

    @staticmethod
    def _import_module(plugin_id: str, path: Path, is_pkg: bool):
        mod_name = f"filemap_plugin_{plugin_id}_{abs(hash(path))}"
        if is_pkg:
            spec = importlib.util.spec_from_file_location(
                mod_name, path, submodule_search_locations=[str(path.parent)])
        else:
            spec = importlib.util.spec_from_file_location(mod_name, path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Eklenti yuklenemedi: {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(mod_name, None)
            raise
        return module

    # ------------------------------------------------------------- registry
    def _register_action(self, plugin_id: str, action_id: str, label: str,
                         callback: Callable[[Context], None],
                         default_keys: list[str]) -> None:
        self._actions.append(ActionSpec(
            id=action_id, label=label, callback=callback,
            plugin_id=plugin_id, default_keys=list(default_keys)))

    def _register_menu(self, plugin_id: str, label: str,
                       callback: Callable[[Context], None]) -> None:
        self._menus.append(MenuSpec(label=label, callback=callback,
                                    plugin_id=plugin_id))

    def _register_submenu(self, plugin_id: str, label: str, provider) -> None:
        self._submenus.append(SubmenuSpec(label=label, provider=provider,
                                          plugin_id=plugin_id))

    def _register_opener(self, plugin_id: str, extensions: list[str],
                         callback: Callable[[Context], None]) -> None:
        exts = {e.lower() if e.startswith(".") else f".{e.lower()}"
                for e in extensions}
        self._openers.append(OpenerSpec(extensions=exts, callback=callback,
                                        plugin_id=plugin_id))

    def actions(self) -> list[ActionSpec]:
        return list(self._actions)

    def menus(self) -> list[MenuSpec]:
        return list(self._menus)

    def submenus(self) -> list[SubmenuSpec]:
        return list(self._submenus)

    def default_keys(self, action_id: str) -> list[str]:
        for action in self._actions:
            if action.id == action_id:
                return list(action.default_keys)
        return []

    def opener_for(self, path: Path) -> OpenerSpec | None:
        suffix = path.suffix.lower()
        for opener in reversed(self._openers):
            if suffix in opener.extensions:
                return opener
        return None

    def build_context(self, plugin_id: str, fm, ui, entry, entries) -> Context:
        return Context(
            fm=fm,
            ui=ui,
            entry=entry,
            entries=entries,
            settings=self.settings(plugin_id),
            plugin_id=plugin_id,
        )

    def run_action(self, action: ActionSpec, ctx: Context) -> None:
        try:
            action.callback(ctx)
        except Exception as exc:  # noqa: BLE001 - hata izolasyonu
            ctx.error(f"Eklenti hatasi ({action.id}): {exc}")

    def run_callback(self, plugin_id: str, callback, ctx: Context) -> None:
        try:
            callback(ctx)
        except Exception as exc:  # noqa: BLE001 - hata izolasyonu
            ctx.error(f"Eklenti hatasi ({plugin_id}): {exc}")


def default_plugin_dirs(config_dir: Path, app_dir: Path) -> list[Path]:
    """Standart eklenti dizinleri (bundled + ortam degiskeni + kullanici)."""
    dirs: list[Path] = [app_dir / "bundled" / "plugins"]
    env = os.environ.get("FILEMAP_PLUGINS", "")
    for part in env.split(os.pathsep):
        if part.strip():
            dirs.append(Path(part.strip()))
    dirs.append(config_dir / "plugins")
    return dirs
