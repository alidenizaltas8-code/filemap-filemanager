# filemap eklentileri

filemap, çekirdeğe dokunmadan yeni işlemler eklemenizi sağlayan bir **eklenti
yükleyici** içerir. Eklentiler Python modülleridir; yüklenirken kodları
çalıştırılır.

## Gelen (bundled) eklentiler

`bundled/plugins/` altında hazır gelen eklentiler:

| id | Ad | Varsayılan tuş | İşlev |
|----|----|----------------|-------|
| `zip` | Zip Eklentisi | `z` / `Z` / `X` | Sıkıştır, aç, aç/kapa |
| `info` | Dosya Bilgisi | `i` | Tür, boyut, izinler, tarih, yol |
| `hash` | SHA-256 Özeti | `y` | Seçili dosyanın SHA-256 değeri |
| `git` | Git Durumu | `v` | Dal ve değişiklik özeti |
| `search` | Dosya Ara | `/` | Alt dizinlerde isimle arama |
| `clip` | Yol Kopyala | `w` | Yolu panoya kopyalar (Termux) |
| `scan` | Disk Tarayıcı | — | Kendi alt menüsü: boyut, en büyük dosyalar, disk |

Bu eklentiler de çekirdekten bağımsızdır; `plugins` ayarıyla kapatılabilir.

## Eklenti dizinleri

Aşağıdaki dizinler taranır (sırayla, aynı id ilk bulunanda kazanır):

1. `<uygulama>/bundled/plugins/` — filemap ile gelen eklentiler (ör. `zip`)
2. `$FILEMAP_PLUGINS` — `:` (Linux) ile ayrılmış ek dizinler
3. `~/.config/filemap/plugins/` — kullanıcı eklentileri
4. `--plugins-dir DIR` — komut satırından eklenen dizinler

Bir eklenti ya tek bir `.py` dosyası ya da `__init__.py` içeren bir paket
dizini olabilir. Eklenti **id**'si dosya/paket adıdır (`zip.py` → `zip`).

Tüm keşfedilen eklentiler varsayılan olarak yüklenir. Belirli bir eklentiyi
kapatmak için `config.json` içinde:

```json
{
  "plugins": { "zip": false }
}
```

`--no-plugins` ile tüm eklentiler devre dışı bırakılabilir (güvenli mod).

## Eklenti yazmak

```python
# ~/.config/filemap/plugins/hello.py
PLUGIN = {"name": "Selamla", "version": "1.0.0"}

def register(api):
    def greet(ctx):
        name = ctx.entry.name if ctx.entry else "(bos)"
        ctx.status(f"Merhaba, {name}!")

    api.register_action("hello.greet", "Selamla", greet, default_keys=["S"])
```

`register(api)` fonksiyonu zorunludur. `PLUGIN` sözlüğü isteğe bağlıdır
(`name`, `version` bilgisi menüde gösterilir).

## API

### `api.register_action(id, label, callback, default_keys=None)`

Çalıştırılabilir bir eylem kaydeder. `id` eklenti önekli olmalıdır
(`zip.compress`). `default_keys` verilirse bu tuşlar başlangıç ataması olur;
kullanıcı bunları **Tuş atama** menüsünden değiştirebilir.

### `api.register_menu(label, callback)`

Ayar menüsündeki **Eklentiler** alt menüsüne bir öğe ekler.
Callback, seçili öğe bağlamıyla çağrılır.

### `api.register_submenu(label, provider)`

Eklentiye **kendi alt menüsünü** verir. `provider(ctx)` çağrılır ve
`(etiket, callback)` çiftlerinden oluşan bir liste döndürmelidir. Eklentiler
menüsünde `+ etiket` olarak görünür; seçilince bu liste açılır, seçilen
öğenin callback'i aynı bağlamla çalışır.

```python
def _menu(ctx):
    return [
        ("Boyut goster", lambda c: c.status("...")),
        ("Disk kullanimi", disk_kullanimi),
    ]

api.register_submenu("Disk tarayici", _menu)
```

`ctx.pick(...)` ile sonuç listesi de gösterebilirsiniz (bkz.
`bundled/plugins/scan.py`).

### `api.register_opener(extensions, callback)`

Uzantıya göre dosya açıcı kaydeder. `o`/`enter` ile bir dosya açılırken
uzantı eşleşirse bu callback kullanılır (ör. `.md` dosyalarını editörde açmak).

```python
api.register_opener([".md", ".markdown"], open_markdown)
```

### `api.settings()`

Eklentiye özel, `config.json` içinde `plugin_settings` altında saklanan kalıcı
sözlüğü döndürür.

## `Context` nesnesi

Tüm callback'ler tek bir `ctx` alır:

| Alan / metot | Açıklama |
|--------------|----------|
| `ctx.fm` | `FileManager` (dosya işlemleri, `current_path`, ...) |
| `ctx.entry` | Seçili `Entry` (yoksa `None`) |
| `ctx.entries` | Geçerli dizindeki `Entry` listesi |
| `ctx.settings` | Eklentiye özel kalıcı ayar sözlüğü |
| `ctx.status(msg)` | Durum çubuğuna mesaj yazar |
| `ctx.error(msg)` | Hata mesajı gösterir |
| `ctx.refresh()` | Liste/bağlam değişikliğini bildirir |
| `ctx.prompt(title, cb)` | Metin girişi ister |
| `ctx.ask(title, cb)` | `prompt` ile aynı (okunabilirlik için) |
| `ctx.pick(title, options, on_select, actions=None)` | Seçim listesi açar; `actions` verilirse callback değeri option yerine action olur |
| `ctx.confirm(title, cb)` | Onay ister (`e`/`h`) |

## Hata izolasyonu

Bir eklentinin içe aktarılması veya `register()` çağrısı hata verirse filemap
çökmez; eklenti "yüklü değil" olarak işaretlenir ve **Eklentiler** menüsünde
hata mesajı görünür.

## Güvenlik

Eklentiler rastgele Python kodu çalıştırır; **yalnızca güvendiğiniz**
eklentileri kullanın. Kullanıcı eklentileri otomatik yüklenir; şüpheli bir
durumda `--no-plugins` veya `"plugins": {"<id>": false}` kullanın.
