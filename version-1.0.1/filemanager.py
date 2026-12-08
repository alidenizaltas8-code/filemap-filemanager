"""Curses tabanli terminal dosya yoneticisi arayuzu."""

from __future__ import annotations

import curses
import locale
from pathlib import Path
from typing import Callable

from fm import FileManager, Entry
from pluginmanager import PluginManager
from themes import ThemeManager, DEFAULT_THEME

locale.setlocale(locale.LC_ALL, "")

KEY_QUIT = {"q", "Q", "\x1b"}  # Esc
KEY_UP = {"k", "K", "KEY_UP"}
KEY_DOWN = {"j", "J", "KEY_DOWN"}
KEY_PGUP = {"KEY_PPAGE", "b", "B"}
KEY_PGDOWN = {"KEY_NPAGE", " "}  # space
KEY_HOME = {"KEY_HOME", "g", "G"}
KEY_END = {"KEY_END"}
KEY_ENTER = {"\n", "\r", "KEY_ENTER", "l", "L"}
KEY_BACK = {"h", "H", "KEY_LEFT", "\x7f", "\b"}
KEY_PARENT = {"^", "u", "U"}
KEY_MENU = {"e", "E", "KEY_F1"}  # ayarlar/tema menusu

# Metin girisinde yalnizca gercek kontrol tuslari; harf takma adlari KULLANILMAZ
PROMPT_ENTER = {"\n", "\r", "KEY_ENTER"}
PROMPT_CANCEL = {"\x1b"}
PROMPT_BACKSPACE = {"\x7f", "\b", "KEY_BACKSPACE"}

DEFAULT_KEY_BINDINGS: dict[str, list[str]] = {
    "quit": ["q", "Q", "\x1b"],
    "up": ["k", "K", "KEY_UP"],
    "down": ["j", "J", "KEY_DOWN"],
    "enter": ["\n", "\r", "KEY_ENTER", "l", "L"],
    "back": ["h", "H", "KEY_LEFT", "\x7f", "\b"],
    "parent": ["^", "u", "U"],
    "home": ["KEY_HOME", "g", "G"],
    "end": ["KEY_END"],
    "pgup": ["KEY_PPAGE", "b", "B"],
    "pgdown": ["KEY_NPAGE", " "],
    "mkdir": ["n"],
    "mkfile": ["f"],
    "delete": ["d"],
    "rename": ["r"],
    "copy": ["c"],
    "move": ["m"],
    "open": ["o"],
    "sort": ["s"],
    "cycle_theme": ["t"],
    "help": ["?"],
    "menu": ["e", "E", "KEY_F1"],
    "refresh": ["R"],
}

BINDING_LABELS: dict[str, str] = {
    "quit": "Cikis",
    "up": "Yukari",
    "down": "Asagi",
    "enter": "Gir / Ac",
    "back": "Geri",
    "parent": "Ust Dizin",
    "home": "Basa Git",
    "end": "Sona Git",
    "pgup": "Sayfa Yukari",
    "pgdown": "Sayfa Asagi",
    "mkdir": "Yeni Dizin",
    "mkfile": "Yeni Dosya",
    "delete": "Sil",
    "rename": "Yeniden Adlandir",
    "copy": "Kopyala",
    "move": "Tasi",
    "open": "Harici Ac",
    "sort": "Sirala",
    "cycle_theme": "Tema Degistir",
    "help": "Yardim",
    "menu": "Ayalar Menu",
    "refresh": "Yenile",
}


class FileManagerUI:
    def __init__(self, stdscr: curses.window, fm: FileManager, tm: ThemeManager,
                 pm: PluginManager | None = None) -> None:
        self.stdscr = stdscr
        self.fm = fm
        self.tm = tm
        self.pm = pm
        self.selected_index = 0
        self.scroll_offset = 0
        self.prompt_input = ""
        self.prompt_active = False
        self.prompt_title = ""
        self.prompt_callback: Callable[[str], None] | None = None
        self.menu_active = False
        self.menu_index = 0
        self._list_active = False
        self._list_options: list[str] = []
        self._list_actions: list[str] | None = None
        self._list_index = 0
        self._list_callback: Callable[[str], None] | None = None
        self._capture_active = False
        self._capture_action = ""
        self._init_colors()
        self.fm.on_change(self._reset_selection)

    def _init_colors(self) -> None:
        curses.start_color()
        curses.use_default_colors()
        curses.curs_set(0)
        theme = self.tm.current
        pairs: dict[str, int] = {
            "normal": 1,
            "selected": 2,
            "directory": 3,
            "executable": 4,
            "header": 5,
            "status": 6,
            "error": 7,
            "highlight": 8,
        }
        for name, pair in pairs.items():
            fg = getattr(theme, name, theme.foreground)
            bg = theme.background
            attr = curses.A_BOLD if theme.bold else curses.A_NORMAL
            try:
                curses.init_pair(pair, fg, bg)
            except curses.error:
                curses.init_pair(pair, fg, -1)
            setattr(self, f"_pair_{name}", attr | curses.color_pair(pair))

    def _refresh_colors(self) -> None:
        self._init_colors()

    def _reset_selection(self) -> None:
        self.selected_index = 0
        self.scroll_offset = 0

    def _keys_for(self, action: str) -> set[str]:
        custom = self.fm.config_get_key_bindings().get(action)
        if custom:
            return set(custom)
        if action in DEFAULT_KEY_BINDINGS:
            return set(DEFAULT_KEY_BINDINGS[action])
        if self.pm is not None:
            return set(self.pm.default_keys(action))
        return set()

    def _binding_labels(self) -> dict[str, str]:
        labels = dict(BINDING_LABELS)
        if self.pm is not None:
            for action in self.pm.actions():
                labels.setdefault(action.id, action.label)
        return labels

    def _attr_for_entry(self, entry: Entry) -> int:
        if entry.is_dir:
            return self._pair_directory
        if entry.executable:
            return self._pair_executable
        return self._pair_normal

    def _draw_header(self, width: int) -> None:
        theme = self.tm.current
        path_str = str(self.fm.current_path)
        if len(path_str) > width - 4:
            path_str = "..." + path_str[-(width - 7):]
        self.stdscr.addnstr(0, 0, f" filemap  |  {path_str} ", width - 1,
                            self._pair_header | curses.A_BOLD)
        self.stdscr.hline(1, 0, curses.ACS_HLINE, width)

    def _draw_list(self, height: int, width: int) -> None:
        entries = self.fm.list_dir()
        total = len(entries)
        if total == 0:
            self.stdscr.addnstr(3, 2, "(bos dizin)", width - 4, self._pair_normal)
            return

        # clamp selection
        if self.selected_index >= total:
            self.selected_index = max(0, total - 1)
        if self.selected_index < 0:
            self.selected_index = 0

        # scrolling
        view_h = height - 4
        if self.selected_index < self.scroll_offset:
            self.scroll_offset = self.selected_index
        elif self.selected_index >= self.scroll_offset + view_h:
            self.scroll_offset = self.selected_index - view_h + 1
        self.scroll_offset = max(0, min(self.scroll_offset, max(0, total - view_h)))

        visible = entries[self.scroll_offset:self.scroll_offset + view_h]
        for i, entry in enumerate(visible):
            row = 2 + i
            selected = (self.scroll_offset + i) == self.selected_index
            attr = self._pair_selected if selected else self._attr_for_entry(entry)
            icon = "/ " if entry.is_dir else "* " if entry.executable else "  "
            label = f"{icon}{entry.name}"
            size_label = "" if entry.is_dir else self.fm.human_size(entry.size)
            info = f"{label:<{width - 14}}{size_label:>12}"
            if selected:
                self.stdscr.addnstr(row, 0, info, width - 1, attr | curses.A_REVERSE)
            else:
                self.stdscr.addnstr(row, 0, info, width - 1, attr)

    def _draw_status(self, height: int, width: int) -> None:
        theme = self.tm.current
        msg = self.fm.error or self.fm.status
        attr = self._pair_error if self.fm.error else self._pair_status
        self.stdscr.addnstr(height - 2, 0, msg, width - 1, attr)
        hint = f" tema:{self.tm.current_name}  (q=cikis, ?=yardim)"
        self.stdscr.addnstr(height - 1, 0, hint, width - 1, self._pair_highlight)

    def _draw_prompt(self, height: int, width: int) -> None:
        if not self.prompt_active:
            return
        box_y = height // 2 - 2
        box_x = 2
        box_w = width - 4
        self.stdscr.attron(self._pair_header | curses.A_BOLD)
        self.stdscr.addnstr(box_y, box_x, self.prompt_title, box_w - 2)
        self.stdscr.attroff(self._pair_header | curses.A_BOLD)
        self.stdscr.addnstr(box_y + 1, box_x, self.prompt_input + " ", box_w - 2,
                            self._pair_normal)
        self.stdscr.move(box_y + 1, box_x + len(self.prompt_input))

    # ------------------------------------------------------------------ menu
    def _menu_items(self) -> list[tuple[str, str]]:
        items: list[tuple[str, str]] = []
        items.append(("temalar", "theme"))
        items.append(("tus atama", "keys"))
        items.append(("eklentiler", "plugins"))
        items.append((
            f"silme onayi: {'acik' if self.fm.config_confirm_delete() else 'kapali'}",
            "confirm",
        ))
        items.append(("geri don", "back"))
        return items

    def _draw_menu(self, height: int, width: int) -> None:
        items = self._menu_items()
        box_y = max(2, height // 2 - len(items) // 2 - 2)
        box_x = max(2, width // 2 - 20)
        box_w = min(40, width - 4)
        title = " AYARLAR / TEMALAR "
        self.stdscr.attron(self._pair_header | curses.A_BOLD)
        self.stdscr.addnstr(box_y, box_x, title, box_w - 2)
        self.stdscr.attroff(self._pair_header | curses.A_BOLD)
        for i, (label, _) in enumerate(items):
            row = box_y + 2 + i
            if row >= height - 1:
                break
            attr = self._pair_selected if i == self.menu_index else self._pair_normal
            prefix = "> " if i == self.menu_index else "  "
            text = f"{prefix}{label}"
            self.stdscr.addnstr(row, box_x, text, box_w - 2,
                                attr | (curses.A_REVERSE if i == self.menu_index else 0))

    def _handle_menu(self, key: str) -> None:
        items = self._menu_items()
        if not items:
            self._close_menu()
            return
        if key in KEY_QUIT:
            self._close_menu()
            return
        if key in KEY_UP:
            self.menu_index = (self.menu_index - 1) % len(items)
        elif key in KEY_DOWN:
            self.menu_index = (self.menu_index + 1) % len(items)
        elif key in KEY_ENTER:
            self._activate_menu_item(items[self.menu_index])
        elif key in KEY_BACK:
            self._close_menu()

    def _activate_menu_item(self, item: tuple[str, str]) -> None:
        _, kind = item
        if kind == "theme":
            self._open_theme_picker()
        elif kind == "keys":
            self._close_menu()
            self._open_bindings_menu()
        elif kind == "plugins":
            self._close_menu()
            self._open_plugins_menu()
        elif kind == "confirm":
            self.fm.config_set_confirm(not self.fm.config_confirm_delete())
            self.menu_index = 0
        elif kind == "back":
            self._close_menu()

    # --------------------------------------------------------------- plugins
    def _open_plugins_menu(self) -> None:
        if self.pm is None:
            self.fm.set_error("Eklenti yoneticisi yuklu degil")
            return
        options: list[str] = []
        actions: list[str] = []
        for info in self.pm.plugins():
            state = "acik" if info.enabled else "kapali"
            line = f"{info.name} ({info.id}) - {state}"
            if info.error:
                line += f" [HATA: {info.error}]"
            options.append(line)
            actions.append(f"plugin:{info.id}")
        for i, menu in enumerate(self.pm.menus()):
            options.append(f"> {menu.label}")
            actions.append(f"menu:{i}")
        for i, submenu in enumerate(self.pm.submenus()):
            options.append(f"+ {submenu.label}")
            actions.append(f"submenu:{i}")
        options.append("Yeniden yukle")
        actions.append("__reload__")
        options.append("Geri")
        actions.append("__back__")
        self._prompt_list("Eklentiler", options, 0,
                          self._on_plugin_choice, actions=actions)

    def _on_plugin_choice(self, choice: str) -> None:
        if self.pm is None:
            return
        if choice == "__back__":
            return
        if choice == "__reload__":
            self.pm.reload()
            self.fm.set_status("Eklentiler yeniden yuklendi")
            return
        if choice.startswith("plugin:"):
            pid = choice[len("plugin:"):]
            new_value = not self.pm.is_enabled(pid)
            self.pm.set_enabled(pid, new_value)
            self.pm.reload()
            self.fm.set_status(f"Eklenti {pid}: {'acik' if new_value else 'kapali'}")
            return
        if choice.startswith("menu:"):
            idx = int(choice[len("menu:"):])
            menus = self.pm.menus()
            if idx >= len(menus):
                return
            menu = menus[idx]
            entries = self.fm.list_dir()
            entry = self._selected_entry(entries)
            ctx = self.pm.build_context(menu.plugin_id, self.fm, self, entry, entries)
            self.pm.run_callback(menu.plugin_id, menu.callback, ctx)
            return
        if choice.startswith("submenu:"):
            idx = int(choice[len("submenu:"):])
            submenus = self.pm.submenus()
            if idx >= len(submenus):
                return
            submenu = submenus[idx]
            entries = self.fm.list_dir()
            entry = self._selected_entry(entries)
            ctx = self.pm.build_context(submenu.plugin_id, self.fm, self, entry, entries)
            try:
                items = submenu.provider(ctx) or []
            except Exception as exc:  # noqa: BLE001 - hata izolasyonu
                self.fm.set_error(f"Eklenti hatasi ({submenu.plugin_id}): {exc}")
                return
            if not items:
                self.fm.set_status(f"{submenu.label}: oge yok")
                return
            labels = [label for label, _ in items]
            callbacks = [cb for _, cb in items]

            def on_select(selected: str) -> None:
                if selected not in labels:
                    return
                callback = callbacks[labels.index(selected)]
                self.pm.run_callback(submenu.plugin_id, callback, ctx)

            self._prompt_list(submenu.label, labels, 0, on_select)
            return

    def _selected_entry(self, entries: list[Entry]) -> Entry | None:
        if not entries:
            return None
        idx = min(self.selected_index, len(entries) - 1)
        return entries[idx]

    # --------------------------------------------------------------- theme
    def _open_theme_picker(self) -> None:
        themes = self.tm.list_themes()
        if not themes:
            return
        idx = themes.index(self.tm.current_name) if self.tm.current_name in themes else 0
        self._prompt_list("Tema secin", themes, idx, self._apply_theme)

    def _apply_theme(self, name: str) -> None:
        self.tm.set_theme(name)
        self._refresh_colors()
        self.fm.set_status(f"Tema: {name}")
        self._close_menu()

    def _close_menu(self) -> None:
        self.menu_active = False
        self.menu_index = 0

    def _prompt_list(self, title: str, options: list[str], start: int,
                     callback: Callable[[str], None],
                     actions: list[str] | None = None) -> None:
        self.prompt_active = True
        self.prompt_title = title
        self.prompt_input = ""
        self.prompt_callback = None
        self._list_active = True
        self._list_options = options
        self._list_actions = actions
        self._list_index = max(0, min(start, len(options) - 1))
        self._list_callback = callback

    def _handle_list(self, key: str) -> None:
        if not self._list_active:
            return
        if key in KEY_QUIT:
            self._list_active = False
            self.prompt_active = False
            self.prompt_callback = None
            self._list_actions = None
            return
        if key in KEY_UP:
            self._list_index = (self._list_index - 1) % len(self._list_options)
        elif key in KEY_DOWN:
            self._list_index = (self._list_index + 1) % len(self._list_options)
        elif key in KEY_ENTER:
            cb = self._list_callback
            if self._list_actions is not None:
                choice = self._list_actions[self._list_index]
            else:
                choice = self._list_options[self._list_index]
            self._list_active = False
            self.prompt_active = False
            self.prompt_callback = None
            self._list_actions = None
            if cb:
                cb(choice)
            return
        elif key in KEY_BACK:
            self._list_active = False
            self.prompt_active = False
            self.prompt_callback = None
            self._list_actions = None
            return

    def _open_bindings_menu(self) -> None:
        labels = self._binding_labels()
        actions = list(labels.keys())
        options = []
        for action in actions:
            keys = "/".join(self._keys_for(action))
            options.append(f"{labels[action]}: {keys}")
        options.append("Tumunu varsayilana sifirla")
        actions.append("__reset__")
        self._prompt_list("Tus atama - islem secin", options, 0,
                          self._on_binding_choice, actions=actions)

    def _on_binding_choice(self, action: str) -> None:
        if action == "__reset__":
            self.fm.config_reset_key_bindings()
            self.fm.set_status("Tus atamalari varsayilana sifirlandi")
            return
        self._capture_active = True
        self._capture_action = action

    def _capture_key(self, key: str) -> None:
        if key == "\x1b":
            self._capture_active = False
            self._capture_action = ""
            self.fm.set_status("Tus atama iptal edildi")
            return
        self.fm.config_set_key_binding(self._capture_action, [key])
        label = self._binding_labels().get(self._capture_action, self._capture_action)
        self.fm.set_status(f"Atandi: {label} = {self._display_key(key)}")
        self._capture_active = False
        self._capture_action = ""

    @staticmethod
    def _display_key(key: str) -> str:
        special = {
            "\n": "Enter", "\r": "Enter", "\x7f": "Backspace", "\b": "Backspace",
            " ": "Space", "\t": "Tab",
        }
        return special.get(key, key)

    def _draw_list_picker(self, height: int, width: int) -> None:
        if not self._list_active:
            return
        n = len(self._list_options)
        box_y = max(2, height // 2 - n // 2 - 2)
        box_x = max(2, width // 2 - 20)
        box_w = min(40, width - 4)
        self.stdscr.attron(self._pair_header | curses.A_BOLD)
        self.stdscr.addnstr(box_y, box_x, self.prompt_title, box_w - 2)
        self.stdscr.attroff(self._pair_header | curses.A_BOLD)
        avail = max(1, (height - 1) - (box_y + 2))
        offset = 0
        if self._list_index >= avail:
            offset = self._list_index - avail + 1
        offset = max(0, min(offset, max(0, n - avail)))
        for pos in range(avail):
            i = offset + pos
            if i >= n:
                break
            row = box_y + 2 + pos
            opt = self._list_options[i]
            attr = self._pair_selected if i == self._list_index else self._pair_normal
            prefix = "> " if i == self._list_index else "  "
            self.stdscr.addnstr(row, box_x, f"{prefix}{opt}", box_w - 2,
                                attr | (curses.A_REVERSE if i == self._list_index else 0))

    def draw(self) -> None:
        self.stdscr.erase()
        height, width = self.stdscr.getmaxyx()
        if height < 8 or width < 20:
            self.stdscr.addnstr(0, 0, "Terminal cok kucuk", 20, self._pair_error)
            self.stdscr.refresh()
            return
        self._draw_header(width)
        if self.menu_active:
            self._draw_menu(height, width)
        else:
            self._draw_list(height, width)
            if self._list_active:
                self._draw_list_picker(height, width)
            elif self._capture_active:
                self._draw_capture(height, width)
            elif self.prompt_active:
                self._draw_prompt(height, width)
            else:
                self._draw_status(height, width)
        self.stdscr.refresh()

    def _draw_capture(self, height: int, width: int) -> None:
        box_y = height // 2 - 1
        box_x = 2
        box_w = width - 4
        label = self._binding_labels().get(self._capture_action, self._capture_action)
        self.stdscr.attron(self._pair_header | curses.A_BOLD)
        self.stdscr.addnstr(box_y, box_x, f"'{label}' icin yeni tusa basin (Esc=iptal)",
                            box_w - 2)
        self.stdscr.attroff(self._pair_header | curses.A_BOLD)

    # ------------------------------------------------------------------ input
    def run(self) -> None:
        while True:
            self.draw()
            try:
                key = self.stdscr.getkey()
            except curses.error:
                continue
            if self._capture_active:
                self._capture_key(key)
            elif self.menu_active:
                self._handle_menu(key)
            elif self._list_active:
                self._handle_list(key)
            elif self.prompt_active:
                self._handle_prompt(key)
            else:
                self._handle_normal(key)

    def _open_menu(self) -> None:
        self.menu_active = True
        self.menu_index = 0

    def _handle_normal(self, key: str) -> None:
        entries = self.fm.list_dir()
        total = len(entries)

        if key in self._keys_for("quit"):
            raise SystemExit(0)

        if key in self._keys_for("up"):
            self.selected_index = max(0, self.selected_index - 1)
        elif key in self._keys_for("down"):
            self.selected_index = min(total - 1, self.selected_index + 1)
        elif key in self._keys_for("enter"):
            if total:
                self._open_entry(entries[self.selected_index])
        elif key in self._keys_for("back") or key in self._keys_for("parent"):
            self.fm.go_parent()
        elif key in self._keys_for("home"):
            self.selected_index = 0
        elif key in self._keys_for("end"):
            self.selected_index = max(0, total - 1)
        elif key in self._keys_for("pgup"):
            self.selected_index = max(0, self.selected_index - (self._view_h() - 1))
        elif key in self._keys_for("pgdown"):
            self.selected_index = min(total - 1, self.selected_index + (self._view_h() - 1))
        elif key in self._keys_for("mkdir"):
            self._prompt("Yeni dizin adi:", self.fm.create_dir)
        elif key in self._keys_for("mkfile"):
            self._prompt("Yeni dosya adi:", self.fm.create_file)
        elif key in self._keys_for("delete"):
            if total:
                self._confirm(f"Silinsin mi: {entries[self.selected_index].name}?",
                              lambda _: self.fm.delete(entries[self.selected_index]))
        elif key in self._keys_for("rename"):
            if total:
                self._prompt(f"Yeni ad ({entries[self.selected_index].name}):",
                             lambda new: self.fm.rename(entries[self.selected_index], new))
        elif key in self._keys_for("copy"):
            if total:
                self._prompt("Hedef dizin (bos=su anki):",
                             lambda dest: self.fm.copy(entries[self.selected_index],
                                                       Path(dest).resolve() if dest else None))
        elif key in self._keys_for("move"):
            if total:
                self._prompt("Hedef dizin (bos=su anki):",
                             lambda dest: self.fm.move(entries[self.selected_index],
                                                       Path(dest).resolve() if dest else None))
        elif key in self._keys_for("open"):
            if total:
                self._open_entry(entries[self.selected_index])
        elif key in self._keys_for("sort"):
            keys = {"1": "name", "2": "size", "3": "mtime"}
            self._prompt("Sirala (1=isim, 2=boyut, 3=degisim):",
                         lambda k: self.fm.set_sort(keys.get(k, "name")))
        elif key in self._keys_for("cycle_theme"):
            self._cycle_theme()
        elif key in self._keys_for("help"):
            self._show_help()
        elif key in self._keys_for("menu"):
            self._open_menu()
        elif key in self._keys_for("refresh"):
            self.fm.clear_messages()
            self._notify()
        else:
            self._dispatch_plugin(key, entries)

    def _open_entry(self, entry: Entry) -> None:
        if entry.is_dir:
            self.fm.enter(entry)
            return
        if self.pm is not None:
            opener = self.pm.opener_for(entry.path)
            if opener is not None:
                entries = self.fm.list_dir()
                ctx = self.pm.build_context(opener.plugin_id, self.fm, self, entry, entries)
                self.pm.run_callback(opener.plugin_id, opener.callback, ctx)
                return
        self.fm.open_file(entry)

    def _dispatch_plugin(self, key: str, entries: list[Entry]) -> None:
        if self.pm is None:
            return
        for action in self.pm.actions():
            if key in self._keys_for(action.id):
                entry = self._selected_entry(entries)
                ctx = self.pm.build_context(action.plugin_id, self.fm, self, entry, entries)
                self.pm.run_action(action, ctx)
                return

    def _view_h(self) -> int:
        h, _ = self.stdscr.getmaxyx()
        return max(1, h - 4)

    def _cycle_theme(self) -> None:
        themes = self.tm.list_themes()
        idx = themes.index(self.tm.current_name) if self.tm.current_name in themes else 0
        next_name = themes[(idx + 1) % len(themes)]
        self.tm.set_theme(next_name)
        self._refresh_colors()
        self.fm.set_status(f"Tema: {next_name}")

    # ---------------------------------------------------------------- prompts
    def _prompt(self, title: str, callback: Callable[[str], None]) -> None:
        self.prompt_active = True
        self.prompt_title = title
        self.prompt_input = ""
        self.prompt_callback = callback

    def _confirm(self, title: str, callback: Callable[[str], None]) -> None:
        self._prompt(title + " (e/h)", lambda ans: callback(ans) if ans.lower() == "e" else None)

    def _handle_prompt(self, key: str) -> None:
        if key in PROMPT_CANCEL:
            self.prompt_active = False
            self.prompt_callback = None
            return
        if key in PROMPT_ENTER:
            cb = self.prompt_callback
            self.prompt_active = False
            self.prompt_callback = None
            if cb:
                cb(self.prompt_input)
            return
        if key in PROMPT_BACKSPACE:
            self.prompt_input = self.prompt_input[:-1]
            return
        if len(key) == 1 and key.isprintable():
            self.prompt_input += key

    # ---------------------------------------------------------------- help
    def _show_help(self) -> None:
        help_text = [
            "FILEMAP - terminal dosya yoneticisi",
            "",
            "Gezinme: yukari/asagi (j/k), enter gir, h/geri, u/ust dizin",
            "Islemler: n=dizin olustur, f=dosya olustur, d=sil, r=yeniden adlandir",
            "          c=kopyala, m=tasi, o=ac, s=sirala, t=tema degistir",
            "Zip:      Z=sikistir, X=zip ac, z=eklentiyi ac/kapa (eklenti)",
            "Eklenti:  i=bilgi, y=sha256, v=git, /=ara, w=yol kopyala",
            "Ayarlar:  e=menu (tema, tus atama, eklentiler) - R=yenile",
            "Cikis: q",
        ]
        h, w = self.stdscr.getmaxyx()
        self.stdscr.erase()
        for i, line in enumerate(help_text):
            if i < h - 1:
                self.stdscr.addnstr(i, 2, line, w - 4, self._pair_normal)
        self.stdscr.addnstr(h - 2, 2, "Devam etmek icin bir tusa basiniz...", w - 4, self._pair_status)
        self.stdscr.refresh()
        self.stdscr.getkey()


def main(stdscr: curses.window, start_path: Path | None = None,
         theme_name: str = DEFAULT_THEME, fm: FileManager | None = None,
         cfg=None, pm: PluginManager | None = None) -> None:
    tm = ThemeManager()
    if theme_name in tm.list_themes():
        tm.set_theme(theme_name)
    if fm is None:
        fm = FileManager(start_path)
    if cfg is not None:
        fm.config_set_confirm(cfg.config.confirm_delete)
        fm.config_set_key_bindings(cfg.config.key_bindings)
    ui = FileManagerUI(stdscr, fm, tm, pm)
    try:
        ui.run()
    finally:
        if cfg is not None:
            cfg.config.theme = tm.current_name
            cfg.config.confirm_delete = fm.config_confirm_delete()
            cfg.config.key_bindings = fm.config_get_key_bindings()
            cfg.save()
