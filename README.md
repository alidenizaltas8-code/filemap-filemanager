# filemap

**v1.0.0**

Tema destekli, özelleştirilebilir ve açık kaynak bir terminal dosya yöneticisi (Python + curses).

## Özellikler

- Dizin gezinme (yukarı/aşağı, gir, geri, üst dizin)
- Dosya/dizin oluşturma, silme, yeniden adlandırma, kopyalama, taşıma
- Dosya açma (xdg-open / startfile)
- İsim/boyut/değişime göre sıralama
- Tema sistemi: dark, light, matrix, retro (+ özel temalar kaydedilebilir)
- Özelleştirilebilir tuş atamaları (menüden, kalıcı olarak kaydedilir)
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
| `z` | Zip eklentisini aç/kapa |
| `Z` | Seçili dosya/dizini sıkıştır (`.zip` oluştur) |
| `X` | Seçili `.zip` arşivini aç (klasöre çıkar) |
| `e` / `F1` | Ayarlar / tema menüsünü aç |
| `R` | Yeniden yükle / mesajları temizle |
| `q` / `Esc` | Çıkış |
| `?` | Yardım ekranı |

## Menü

`e` (veya `F1`) ile açılan menüde:

- **Temalar**: mevcut temalardan birini seçer (`dark`, `light`, `matrix`, `retro`).
- **Tuş atama**: bir işlem seçip ardından istediğiniz tuşa basarak atamayı değiştirir. "Tümünü varsayılana sıfırla" ile geri dönülür.
- **Zip eklentisi**: açık/kapalı geçiş açarı. Açıkken **Zip oluştur (seçili)** ve **Zip aç (seçili)** işlemleri çalışır. Doğrudan `z` (aç/kapa), `Z` (sıkıştır), `X` (aç) tuşlarıyla da kullanılabilir; tuşlar Tuş atama menüsünden değiştirilebilir.
- **Silme onayı**: açık/kapalı geçiş açarı.
- **Geri dön**: menüyü kapar.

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
  "zip_enabled": true,
  "key_bindings": {
    "delete": ["D"]
  }
}
```

## Lisans

MIT — açık kaynak, serbestçe kullanılabilir ve değiştirilebilir. Ayrıntılar için [LICENSE](LICENSE).
