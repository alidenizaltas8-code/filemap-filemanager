"""filemap - tema destekli terminal dosya yoneticisi."""

from __future__ import annotations

import argparse
import curses
import sys
from pathlib import Path

from config import ConfigManager
from filemanager import main as ui_main
from fm import FileManager
from pluginmanager import PluginManager, default_plugin_dirs
from themes import DEFAULT_THEME

__version__ = "1.0.1"

APP_DIR = Path(__file__).resolve().parent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="filemap",
        description="Tema destekli, özelleştirilebilir terminal dosya yoneticisi.",
    )
    parser.add_argument("path", nargs="?", default="",
                        help="Baslangic dizini (varsayilan: mevcut dizin)")
    parser.add_argument("-t", "--theme", default=DEFAULT_THEME,
                        help=f"Baslangic temasi (varsayilan: {DEFAULT_THEME})")
    parser.add_argument("-c", "--config-dir", default=None,
                        help="Yapilandirma dizini (varsayilan: ~/.config/filemap)")
    parser.add_argument("-p", "--plugins-dir", action="append", default=[],
                        help="Ek eklenti dizini (birden fazla verilebilir)")
    parser.add_argument("--no-plugins", action="store_true",
                        help="Eklentileri yukleme (guvenli mod)")
    parser.add_argument("-V", "--version", action="version",
                        version=f"filemap {__version__}")
    return parser


def run() -> int:
    args = build_parser().parse_args()
    start_path = Path(args.path).resolve() if args.path else Path.cwd()
    if not start_path.exists() or not start_path.is_dir():
        print(f"Gecersiz dizin: {start_path}", file=sys.stderr)
        return 1

    cfg = ConfigManager(Path(args.config_dir) if args.config_dir else None)
    theme = args.theme if args.theme else cfg.config.theme

    fm = FileManager(start_path)
    fm.config_set_confirm(cfg.config.confirm_delete)

    plugin_dirs = default_plugin_dirs(cfg.config_dir, APP_DIR)
    plugin_dirs.extend(args.plugins_dir)
    pm = PluginManager(cfg, plugin_dirs, enabled=not args.no_plugins)
    pm.load_all()

    try:
        curses.wrapper(ui_main, start_path, theme, fm, cfg, pm)
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
