# TikTok Sticker Exporter

🇪🇸 Español · [🇬🇧 English below](#english)

Pequeño script en Python para **sacar tus stickers de TikTok de la caché de un móvil Android con root** y pasarlos al PC: los estáticos a **PNG** (con transparencia) y los animados a **GIF**.

> Es un proyecto personal para aprender, hecho con la ayuda de una IA (Claude Code). Lo he probado **solo en mi equipo** (ver más abajo), así que no te prometo que funcione igual en el tuyo.

## ¿Qué hace?

1. Se conecta al móvil por `adb` (con root) y copia los archivos `.cnt` de la carpeta de stickers de TikTok.
2. Mira los primeros bytes de cada archivo para saber qué tipo de imagen es (no se fía de la extensión).
3. Guarda una copia **idéntica** de cada archivo único en `originals/`.
4. Imagen estática → PNG (`static_png/`). Imagen animada → GIF (`animated_gif/`).
5. Cualquier otra cosa (JPEG, HEIC, texto...) se copia a `other/` sin convertir.
6. Crea `manifest.csv` con una fila por archivo (formato, tamaño, nº de frames, avisos...).

El script comprueba su propio trabajo: mismo tamaño, mismos píxeles RGBA en los PNG, y mismo nº de frames, tiempos y repeticiones en los GIF.

## Dónde lo he probado (y SOLO aquí)

| Parte | Versión |
|---|---|
| PC | Arch Linux, kernel 7.2.10 |
| Python | 3.14.8, con Pillow 13.0.0 |
| Herramientas | `adb`, `tar` de GNU |
| Móvil | Xiaomi Redmi Note 8 Pro, Android 11, root con Magisk, USB por cable |
| App | TikTok, paquete `com.zhiliaoapp.musically` |

Resultado en mi móvil: 73 archivos `.cnt` → 57 estáticos (PNG) y 16 animados (GIF), sin errores.

## Requisitos

- Móvil Android **con root** (el script ejecuta `su`) y **depuración USB** activada.
- `adb` instalado en el PC y el móvil autorizado (`adb devices` debe mostrarlo como `device`).
- Python 3 y Pillow: `pip install Pillow`
- `tar` de GNU (viene en Linux).
- La primera vez Magisk puede pedirte en el móvil que concedas root a la shell de adb: acepta.

## Uso

```bash
git clone <url-de-este-repo>
cd <carpeta>
python extract_stickers.py
```

Todo se crea **junto al script**. Opcionalmente puedes indicar el paquete: `python extract_stickers.py --pkg com.zhiliaoapp.musically`.
Si `raw/` ya tiene archivos no vuelve a copiarlos del móvil; para empezar de cero, borra `raw/`.

El móvil **no se modifica**: solo se lee (no se usa carpeta temporal en el móvil).

## Limitaciones

- **Necesita root.** Sin root no puede leer `/sdcard/Android/data/` en Android 11 o superior.
- **Solo ve lo que TikTok tiene en caché.** Si la app limpió la caché o nunca cargaste un sticker, no estará.
- La **ruta de los stickers está fijada** en el script (`picture/fresco_custom_cache/stable_sticker/v2.ols100.1`). En otras versiones de TikTok puede ser distinta. En mi móvil, otras carpetas de la caché eran avatares e iconos, no stickers.
- **Los GIF pierden calidad**, es una limitación del formato GIF: máximo 256 colores por frame y transparencia de todo o nada. En mis pruebas los 16 GIF superaron los 256 colores y 1 tenía píxeles semitransparentes. Esos avisos quedan en la columna `notes` de `manifest.csv` (`LOSSY`). Los archivos originales sin pérdida siguen en `originals/`.
- Los archivos **HEIC/HEIF, JPEG o de texto** no se convierten (van a `other/`). En mi móvil, con la carpeta de stickers, no apareció ninguno.
- Usa una función **interna de Pillow** para no perder frames repetidos; una versión futura de Pillow podría romperla.
- Solo probado con el paquete `com.zhiliaoapp.musically`. El script también busca `com.ss.android.ugc.trill`, pero **no lo he probado**.

## Otros entornos donde *podría* funcionar (sin probar)

- Otras distribuciones Linux (Ubuntu, Debian, Fedora...) con `adb`, Python 3, Pillow y `tar` de GNU.
- Otros móviles Android con root (Android 10–13) y con la misma estructura de caché de TikTok.
- Windows con WSL, o macOS: **dudo que funcione tal cual** (el script usa `tar --wildcards` de GNU y el `adb` de WSL no ve USB fácilmente).

Si lo pruebas en otro entorno, ¡cuéntame qué tal!

## Aviso

Usa esto solo con **tus propios datos** en **tu propio móvil**. Los stickers pueden tener derechos de autor de sus creadores; no están pensados para redistribuirse. No está afiliado a TikTok.

## Licencia

[MIT](LICENSE). Puedes usarlo, modificarlo y compartirlo libremente, también con fines comerciales, siempre que mantengas el aviso de copyright y la licencia.

---

<a id="english"></a>

# TikTok Sticker Exporter (English)

A small Python script that **extracts your TikTok stickers from the cache of a rooted Android phone** to your PC: static ones to **PNG** (transparency kept) and animated ones to **GIF**.

> This is a personal learning project, built with the help of an AI (Claude Code). I have tested it **only on my own setup** (see below), so I can't promise it will work the same on yours.

## What does it do?

1. Connects to the phone through `adb` (as root) and copies the `.cnt` files from TikTok's sticker folder.
2. Reads the first bytes of each file to find out the real image type (it does not trust the extension).
3. Saves an **identical** copy of each unique file in `originals/`.
4. Static image → PNG (`static_png/`). Animated image → GIF (`animated_gif/`).
5. Anything else (JPEG, HEIC, text...) is copied to `other/` without conversion.
6. Creates `manifest.csv` with one row per file (format, size, frame count, warnings...).

The script checks its own work: same size, same RGBA pixels for PNGs, and same frame count, delays and loop count for GIFs.

## Where it was tested (and ONLY here)

| Part | Version |
|---|---|
| PC | Arch Linux, kernel 7.2.10 |
| Python | 3.14.8, with Pillow 13.0.0 |
| Tools | `adb`, GNU `tar` |
| Phone | Xiaomi Redmi Note 8 Pro, Android 11, rooted with Magisk, USB cable |
| App | TikTok, package `com.zhiliaoapp.musically` |

Result on my phone: 73 `.cnt` files → 57 static (PNG) and 16 animated (GIF), no errors.

## Requirements

- A **rooted** Android phone (the script runs `su`) with **USB debugging** on.
- `adb` installed on the PC and the phone authorized (`adb devices` must show `device`).
- Python 3 and Pillow: `pip install Pillow`
- GNU `tar` (included in Linux).
- The first time, Magisk may ask on the phone to grant root to the adb shell: accept.

## Usage

```bash
git clone <this-repo-url>
cd <folder>
python extract_stickers.py
```

Everything is created **next to the script**. You can optionally choose the package: `python extract_stickers.py --pkg com.zhiliaoapp.musically`.
If `raw/` already has files, it won't pull from the phone again; to start over, delete `raw/`.

The phone is **not modified**: it is only read (no temporary folder is used on the phone).

## Limitations

- **Root is required.** Without root it cannot read `/sdcard/Android/data/` on Android 11 or newer.
- **It only sees what TikTok has cached.** If the app cleared its cache, or you never loaded a sticker, it won't be there.
- The **sticker path is hard-coded** (`picture/fresco_custom_cache/stable_sticker/v2.ols100.1`). Other TikTok versions may use a different path. On my phone, the other cache folders held avatars and icons, not stickers.
- **GIFs lose quality**, a limit of the GIF format itself: max. 256 colours per frame and all-or-nothing transparency. In my tests all 16 GIFs exceeded 256 colours and 1 had semi-transparent pixels. These warnings appear in the `notes` column of `manifest.csv` (`LOSSY`). The lossless originals stay in `originals/`.
- **HEIC/HEIF, JPEG or text** files are not converted (they go to `other/`). None showed up in the sticker folder on my phone.
- It uses an **internal Pillow function** to avoid dropping repeated frames; a future Pillow version could break it.
- Only tested with package `com.zhiliaoapp.musically`. The script also looks for `com.ss.android.ugc.trill`, but **I haven't tested it**.

## Other environments where it *might* work (untested)

- Other Linux distributions (Ubuntu, Debian, Fedora...) with `adb`, Python 3, Pillow and GNU `tar`.
- Other rooted Android phones (Android 10–13) with the same TikTok cache layout.
- Windows with WSL, or macOS: **I doubt it works as-is** (the script uses GNU `tar --wildcards`, and WSL's `adb` doesn't easily see USB devices).

If you try it on another setup, let me know how it goes!

## Disclaimer

Use this only with **your own data** on **your own phone**. Stickers may be copyrighted by their creators and are not meant to be redistributed. Not affiliated with TikTok.

## License

[MIT](LICENSE). You may use, modify and share it freely, including for commercial purposes, as long as you keep the copyright notice and the license.
