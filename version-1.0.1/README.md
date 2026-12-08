# filemap

**v1.0.1**

Tema destekli, özelleştirilebilir ve açık kaynak bir terminal dosya yöneticisi (Python + curses).

## Özellikler

- Dizin gezinme (yukarı/aşağı, gir, geri, üst dizin)
- Dosya/dizin oluşturma, silme, yeniden adlandırma, kopyalama, taşıma
- Dosya açma (xdg-open / startfile) + uzantıya göre eklenti açıcıları
- İsim/boyut/değişime göre sıralama
- Tema sistemi: dark, light, matrix, retro (+ özel temalar kaydedilebilir)
- Özelleştirilebilir tuş atamaları (menüden, kalıcı olarak kaydedilir)
- **Eklenti yükleyici**: dış eklentilerle yeni eylem, menü öğesi, kendi alt menüsü ve açıcı ekleme
- **Yerleşik eklentiler**: zip, dosya bilgisi, SHA-256, git durumu, arama, yol kopyalama, disk tarayıcı
- Son dizin ve tema ayarlarının `~/.config/filemap/config.json` hatırlanması
- Sadece Python standart kütüphanesi ile çalışır

## Kurulum

```bash
cd /data/data/com.termux/files/home/projem/diger-projeler/filemap-filemanager
python main.py
```

Termux'ta çalıştırmak için:

```bash
python main.py /sdcard/Documents
```

## Kontroller

| Tuş | İşlem |
|-----|-------|
| `yukarı / aşağı` (`j`/`k`) | Seçimi hareket ettir |
| `enter` / `l` | Dizin gir veya dosya aç |
| `h` / `sol` / geri | Üst dizine çık |
| `u` / `^` | Üst dizine çık |
| `g` / `G` | Başına / sona git |
| `sayfa yukarı / aşağı` | Sayfa ilerle |
| `n` | Yeni dizin oluştur |
| `f` | Yeni dosya oluştur |
| `d` | Seçiliyi sil (onay istenir) |
| `r` | Yeniden adlandır |
| `c` | Kopyala (hedef dizin ister) |
| `m` | Taşı (hedef dizin ister) |
| `o` | Dosyayı dışarıda aç |
| `s` | Sıralama seç (1=isim, 2=boyut, 3=değişim) |
| `t` | Temayı değiştir (döngüsel) |
| `z` | Zip eklentisini aç/kapa (eklenti) |
| `Z` | Seçili dosya/dizini sıkıştır (`.zip` oluştur) |
| `X` | Seçili `.zip` arşivini aç (klasöre çıkar) |
| `i` | Seçili öğenin bilgisi (tür, boyut, izinler, tarih) |
| `y` | Seçili dosyanın SHA-256 özeti |
| `v` | Git dalı ve değişiklik özeti |
| `/` | Geçerli dizin altında isimle ara |
| `w` | Seçili öğenin yolunu panoya kopyala (Termux) |
| `e` / `F1` | Ayarlar / tema menüsünü aç |
| `R` | Yeniden yükle / mesajları temizle |
| `q` / `Esc` | Çıkış |
| `?` | Yardım ekranı |

## Menü

`e` (veya `F1`) ile açılan menüde:

- **Temalar**: mevcut temalardan birini seçer (`dark`, `light`, `matrix`, `retro`).
- **Tuş atama**: bir işlem seçip ardından istediğiniz tuşa basarak atamayı değiştirir. "Tümünü varsayılana sıfırla" ile geri dönülür. Eklenti eylemleri de bu listede görünür.
- **Eklentiler**: yüklü eklentileri listeler; her birini aç/kapatabilir, yeniden yükleyebilir ve eklentilerin eklediği menü işlemlerini çalıştırabilirsiniz. `+` ile işaretli öğeler eklentinin kendi alt menüsünü açar (ör. **Disk tarayıcı**). Zip eklentisi (oluştur/aç) artık buradadır.
- **Silme onayı**: açık/kapalı geçiş açarı.
- **Geri dön**: menüyü kapar.

### Eklentiler

filemap, dışarıdan yüklenen Python eklentilerini destekler. Eklentiler
`~/.config/filemap/plugins/`, `bundled/plugins/` ve `$FILEMAP_PLUGINS`
dizinlerinden keşfedilir. Kendi eklentinizi yazmak için
[docs/plugins.md](docs/plugins.md) ve [examples/hello_plugin.py](examples/hello_plugin.py)
dosyalarına bakın.

Komut satırı seçenekleri:

```bash
python main.py -p /yol/eklentiler   # ek eklenti dizini
python main.py --no-plugins         # eklentileri yükleme (güvenli mod)
```

### Tuş atama

Menüden **Tuş atama** → değiştirmek istediğiniz işlemi seçin → yeni tuşa basın (Esc = iptal). Atamalar `config.json` içine `key_bindings` olarak kaydedilir ve sonraki açılışta korunur.

Örnek: `sil` işlemini `D` yapmak için menü → Tuş atama → "Sil" → `D`.

Ayarlar `~/.config/filemap/config.json` dosyasında kalıcı olarak saklanır.

## Temalar

Mevcut temalar: `dark`, `light`, `matrix`, `retro`.

Tema değiştirmek için çalışırken `t` tuşuna basın ya da başlangıçta `-t` seçeneğini kullanın:

```bash
python main.py -t matrix
```

Özel tema eklemek için `themes.py`'deki `BUILTIN_THEMES`'e ekleyin veya çalışma anında yeni bir `Theme` nesnesi oluşturup `ThemeManager.add_theme()` ile kaydedin.

## Yapılandırma

Ayarlar `~/.config/filemap/config.json` dosyasında saklanır:

```json
{
  "theme": "dark",
  "last_path": "/sdcard/Documents",
  "show_hidden": false,
  "confirm_delete": true,
  "key_bindings": {
    "delete": ["D"]
  },
  "plugins": {
    "zip": true
  },
  "plugin_settings": {
    "zip": { "enabled": true }
  }
}
```

## Lisans

MIT — açık kaynak, serbestçe kullanılabilir ve değiştirilebilir. Ayrıntılar için [LICENSE](LICENSE).
