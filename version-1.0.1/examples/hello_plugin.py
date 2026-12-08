"""Ornek filemap eklentisi.

Kullanmak icin bu dosyayi eklenti dizinine kopyalayin:

    cp examples/hello_plugin.py ~/.config/filemap/plugins/

veya FILEMAP_PLUGINS ile bu dizini gosterin:

    FILEMAP_PLUGINS=examples python main.py
"""

PLUGIN = {
    "id": "hello",
    "name": "Ornek: Selamla",
    "version": "1.0.0",
}


def register(api) -> None:
    api.settings().setdefault("greeting", "Merhaba")

    def greet(ctx) -> None:
        name = ctx.entry.name if ctx.entry else "(bos)"
        greeting = ctx.settings.get("greeting", "Merhaba")
        ctx.status(f"{greeting}, {name}!")

    def count(ctx) -> None:
        ctx.status(f"Bu dizinde {len(ctx.entries)} oge var")

    api.register_action("hello.greet", "Selamla", greet, default_keys=["S"])
    api.register_menu("Selamla (secili)", greet)
    api.register_menu("Oge say", count)
