"""pluginmanager icin birim testleri (unittest ile, ek bagimlilik yok)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import Config  # noqa: E402
from pluginmanager import PluginManager, default_plugin_dirs  # noqa: E402


class FakeCfg:
    def __init__(self) -> None:
        self.config = Config()
        self.saved = 0

    def save(self) -> None:
        self.saved += 1


class PluginManagerTests(unittest.TestCase):
    def make_manager(self, plugin_dir: Path, enabled: bool = True) -> tuple[PluginManager, FakeCfg]:
        cfg = FakeCfg()
        pm = PluginManager(cfg, [plugin_dir], enabled=enabled)
        pm.load_all()
        return pm, cfg

    def test_discover_and_load_action(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "demo.py").write_text(
                "PLUGIN = {'name': 'Demo', 'version': '2.0'}\n"
                "def register(api):\n"
                "    api.register_action('demo.hi', 'Hi', lambda ctx: None, default_keys=['H'])\n",
                encoding="utf-8",
            )
            pm, _ = self.make_manager(plugin_dir)
            info = pm.plugins_info["demo"]
            self.assertTrue(info.loaded)
            self.assertEqual(info.name, "Demo")
            self.assertEqual(info.version, "2.0")
            actions = pm.actions()
            self.assertEqual(len(actions), 1)
            self.assertEqual(actions[0].id, "demo.hi")
            self.assertEqual(pm.default_keys("demo.hi"), ["H"])

    def test_error_is_isolated(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "broken.py").write_text(
                "def register(api):\n"
                "    raise RuntimeError('patladi')\n",
                encoding="utf-8",
            )
            (plugin_dir / "good.py").write_text(
                "def register(api):\n"
                "    api.register_action('good.ok', 'Ok', lambda ctx: None)\n",
                encoding="utf-8",
            )
            pm, _ = self.make_manager(plugin_dir)
            self.assertFalse(pm.plugins_info["broken"].loaded)
            self.assertIn("patladi", pm.plugins_info["broken"].error)
            self.assertTrue(pm.plugins_info["good"].loaded)
            self.assertEqual([a.id for a in pm.actions()], ["good.ok"])

    def test_enable_disable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "demo.py").write_text(
                "def register(api):\n"
                "    api.register_action('demo.x', 'X', lambda ctx: None)\n",
                encoding="utf-8",
            )
            cfg = FakeCfg()
            pm = PluginManager(cfg, [plugin_dir])
            pm.load_all()
            self.assertTrue(pm.is_enabled("demo"))
            pm.set_enabled("demo", False)
            self.assertGreaterEqual(cfg.saved, 1)
            pm.reload()
            self.assertEqual(pm.actions(), [])
            self.assertFalse(pm.plugins_info["demo"].enabled)

    def test_settings_persist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "setter.py").write_text(
                "def register(api):\n"
                "    api.settings()['counter'] = 3\n",
                encoding="utf-8",
            )
            pm, cfg = self.make_manager(plugin_dir)
            self.assertEqual(cfg.config.plugin_settings["setter"]["counter"], 3)
            self.assertEqual(pm.settings("setter")["counter"], 3)

    def test_opener_for(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "opener.py").write_text(
                "def register(api):\n"
                "    api.register_opener(['md'], lambda ctx: None)\n",
                encoding="utf-8",
            )
            pm, _ = self.make_manager(plugin_dir)
            self.assertIsNotNone(pm.opener_for(Path("notes.md")))
            self.assertIsNone(pm.opener_for(Path("notes.txt")))

    def test_no_plugins_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "demo.py").write_text(
                "def register(api):\n"
                "    api.register_action('demo.x', 'X', lambda ctx: None)\n",
                encoding="utf-8",
            )
            pm, _ = self.make_manager(plugin_dir, enabled=False)
            self.assertEqual(pm.actions(), [])
            self.assertFalse(pm.plugins_info["demo"].loaded)

    def test_default_dirs_include_bundled(self) -> None:
        dirs = default_plugin_dirs(Path("/home/x/.config/filemap"), ROOT)
        self.assertEqual(dirs[0], ROOT / "bundled" / "plugins")

    def test_bundled_zip_registers(self) -> None:
        cfg = FakeCfg()
        pm = PluginManager(cfg, [ROOT / "bundled" / "plugins"])
        pm.load_all()
        self.assertTrue(pm.plugins_info["zip"].loaded)
        ids = {a.id for a in pm.actions()}
        self.assertTrue({"zip.toggle", "zip.compress", "zip.extract"} <= ids)

    def test_all_bundled_plugins_load(self) -> None:
        cfg = FakeCfg()
        pm = PluginManager(cfg, [ROOT / "bundled" / "plugins"])
        pm.load_all()
        loaded = {pid for pid, info in pm.plugins_info.items() if info.loaded}
        self.assertTrue({"zip", "info", "hash", "git", "search", "clip", "scan"} <= loaded)
        for pid, info in pm.plugins_info.items():
            self.assertEqual(info.error, "", f"{pid}: {info.error}")
        keys = {k for a in pm.actions() for k in a.default_keys}
        self.assertTrue({"i", "y", "v", "/", "w"} <= keys)

    def test_submenu_registration_and_provider(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_dir = Path(tmp)
            (plugin_dir / "menu.py").write_text(
                "def register(api):\n"
                "    api.register_submenu('Menu', lambda ctx: [('A', lambda c: None)])\n",
                encoding="utf-8",
            )
            pm, _ = self.make_manager(plugin_dir)
            subs = pm.submenus()
            self.assertEqual(len(subs), 1)
            self.assertEqual(subs[0].label, "Menu")
            fake_ctx = SimpleNamespace()
            items = subs[0].provider(fake_ctx)
            self.assertEqual(items[0][0], "A")

    def test_bundled_scan_has_own_submenu(self) -> None:
        cfg = FakeCfg()
        pm = PluginManager(cfg, [ROOT / "bundled" / "plugins"])
        pm.load_all()
        labels = {sub.label for sub in pm.submenus()}
        self.assertIn("Disk tarayici", labels)


if __name__ == "__main__":
    unittest.main(verbosity=2)
