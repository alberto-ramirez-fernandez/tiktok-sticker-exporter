#!/usr/bin/env python
"""Extract your TikTok stickers from a rooted Android phone and convert them.

What it does, step by step:
  1. Pulls the sticker cache (*.cnt files) from the phone over adb (needs root).
  2. Detects what each file really is by its first bytes (not by its extension).
  3. Copies every unique file untouched to originals/.
  4. Static images -> PNG (transparency kept). Animated images -> GIF.
  5. Writes manifest.csv with one row per file (format, size, frames, notes...).

Re-runnable: raw/ is only pulled when empty; all other outputs are rebuilt each run.
Usage: python extract_stickers.py [--pkg com.zhiliaoapp.musically ...]
"""
import argparse, csv, hashlib, io, shutil, subprocess, sys
from pathlib import Path
from PIL import GifImagePlugin, Image

# Workaround: when two consecutive frames are identical, Pillow silently merges them
# into one when saving a GIF, so the output would have fewer frames than the source.
# We wrap a private Pillow function so identical frames are kept (as a 1-pixel frame).
# shortcut: private Pillow hook; may break on a future Pillow version.
_gb = GifImagePlugin._getbbox
GifImagePlugin._getbbox = lambda a, b: (lambda d, bb: (d, bb or (0, 0, 1, 1)))(*_gb(a, b))

# Everything is created next to this script.
WORK = Path(__file__).resolve().parent
# Columns of manifest.csv
COLS = "source_path sha256 detected_format width height frame_count has_alpha classification output_path status notes".split()


def sh(cmd, **kw):
    """Run a command and return its stdout (raises an error if the command fails)."""
    return subprocess.run(cmd, check=True, capture_output=True, **kw).stdout


def pull(pkgs):
    """Pull each installed package's cache .cnt files into raw/<pkg>/ (single pkg -> raw/)."""
    # Only process the TikTok packages that are actually installed on the phone
    installed = sh(["adb", "shell", "pm", "list", "packages"], text=True)
    found = [p for p in pkgs if f"package:{p}" in installed]
    for p in found:
        # One package -> raw/ ; several packages -> one subfolder each
        dest = WORK / "raw" if len(found) == 1 else WORK / "raw" / p
        if dest.exists() and any(dest.rglob("*.cnt")):
            print(f"raw exists for {p}, not re-pulling"); continue
        # raw/ is never modified once pulled
        dest.mkdir(parents=True, exist_ok=True)
        src = f"/sdcard/Android/data/{p}/cache"
        sub = "picture/fresco_custom_cache/stable_sticker/v2.ols100.1"  # only the sticker cache
        # The phone creates a tar stream (as root) and our PC unpacks it, keeping only *.cnt.
        # Nothing is written on the phone.
        tar = subprocess.Popen(["adb", "exec-out", "su", "-c", f"tar -cf - -C {src} ./{sub}"], stdout=subprocess.PIPE)
        subprocess.run(["tar", "-x", "-C", str(dest), "--wildcards", "*.cnt"], stdin=tar.stdout, check=True)
        # Sanity check: the number of files on the phone must equal the number pulled
        dev = sh(["adb", "shell", "su", "-c", f"find {src}/{sub} -name '*.cnt' | wc -l"], text=True).strip()
        print(f"{p}: device {dev} .cnt, pulled {sum(1 for _ in dest.rglob('*.cnt'))}")


def detect(b):
    """Return the real file type from its first bytes ("magic bytes")."""
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP": return "webp"
    if b[:8] == b"\x89PNG\r\n\x1a\n": return "png"
    if b[:4] == b"GIF8": return "gif"
    if b[:3] == b"\xff\xd8\xff": return "jpg"
    if b[4:8] == b"ftyp":
        return {b"heic": "heic", b"heix": "heic", b"mif1": "heif", b"msf1": "heif"}.get(b[8:12], "mp4")
    if b[:4] == b"\x1aE\xdf\xa3": return "webm"
    # Plain text (some cache entries are config text, not images)
    if len(b) and all(c in range(9, 127) for c in b[:64]): return "txt"
    return "bin"


def frames_of(im):
    """Yield (RGBA frame, duration_ms) for every frame (a static image has one).

    Pillow already applies the blend/dispose rules, so each frame is a full picture.
    """
    for i in range(getattr(im, "n_frames", 1)):
        im.seek(i)
        yield im.convert("RGBA"), im.info.get("duration", 0)


def analyse(frames):
    """Return (has_semi_transparent_pixels, has_more_than_256_colours) for the GIF warnings."""
    semi = many = False
    for f, _ in frames:
        h = f.getchannel("A").histogram()
        semi |= sum(h[1:255]) > 0
        px = f.get_flattened_data() if hasattr(f, 'get_flattened_data') else f.getdata()
        many |= len({p[:3] for p in px if p[3]}) > 256
    return semi, many


def to_gif(frames, loop, out):
    """Save the frames as a GIF.

    GIF allows max. 256 colours per frame and fully transparent/opaque pixels only,
    so this step is lossy. We use one palette per frame, no dithering, and
    palette index 255 as the transparent colour.
    """
    pal_frames = []
    for f, _ in frames:
        # Mask of the pixels that are (mostly) transparent: alpha < 128
        a = f.getchannel("A").point(lambda v: 255 if v < 128 else 0)  # 255 where transparent
        q = f.convert("RGB").quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        # Pad the palette to 256 entries so index 255 is free for transparency
        pal = q.getpalette()[:765]
        q.putpalette(pal + [0] * (768 - len(pal)))
        q.paste(255, mask=a)
        pal_frames.append(q)
    # GIF stores delays in units of 10 ms, so round the original delays
    durs = [int(round(d / 10.0)) * 10 for _, d in frames]
    pal_frames[0].save(out, save_all=True, append_images=pal_frames[1:], duration=durs, loop=loop,
                       transparency=255, disposal=2, optimize=False)
    return durs


def verify_gif(out, w, h, n, durs, loop):
    """Re-open the GIF and check size, frame count, delays and loop count."""
    with Image.open(out) as g:
        got = []
        for i in range(g.n_frames):
            g.seek(i); got.append(g.info.get("duration", 0))
        ok = g.size == (w, h) and g.n_frames == n and got == durs and g.info.get("loop", None) == (loop if loop else g.info.get("loop"))
        return ok, f"gif got {g.size} {g.n_frames}f loop={g.info.get('loop')}"


def main():
    """Whole pipeline: pull -> classify -> convert -> verify -> manifest."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", nargs="*", default=["com.zhiliaoapp.musically", "com.ss.android.ugc.trill"])
    pull(ap.parse_args().pkg)

    # Start from clean output folders (raw/ is left alone)
    for d in ("originals", "static_png", "animated_gif", "other"):
        shutil.rmtree(WORK / d, ignore_errors=True); (WORK / d).mkdir()
    rows, seen = [], {}  # rows = manifest lines; seen = sha256 -> row, to detect duplicates
    for p in sorted((WORK / "raw").rglob("*.cnt")):
        data = p.read_bytes(); sha = hashlib.sha256(data).hexdigest(); fmt = detect(data)
        r = dict.fromkeys(COLS, ""); r.update(source_path=str(p.relative_to(WORK)), sha256=sha, detected_format=fmt)
        rows.append(r)
        # Same content already processed: just reference the first copy
        if sha in seen:
            r.update({k: seen[sha][k] for k in COLS if k not in ("source_path",)}); r["notes"] = "duplicate of " + seen[sha]["source_path"]
            continue
        seen[sha] = r
        # Unique file: keep an untouched copy named after its hash with the real extension
        name = f"{sha[:16]}.{fmt}"
        (WORK / "originals" / name).write_bytes(data)
        notes = []
        try:
            # Not WebP/PNG/GIF (HEIC, JPEG, text...): copy to other/, no conversion
            if fmt not in ("webp", "png", "gif"):
                shutil.copyfile(WORK / "originals" / name, WORK / "other" / name)
                r.update(classification="other", output_path=f"other/{name}", status="ok")
                if fmt in ("jpg",):
                    with Image.open(io.BytesIO(data)) as im: r.update(width=im.width, height=im.height, frame_count=1, has_alpha=False)
                continue
            # Open the image and read all its frames
            with Image.open(io.BytesIO(data)) as im:
                w, h = im.size; n = getattr(im, "n_frames", 1); loop = im.info.get("loop", 0)
                frames = list(frames_of(im))
                alpha = any(f.getchannel("A").getextrema()[0] < 255 for f, _ in frames)
            r.update(width=w, height=h, frame_count=n, has_alpha=alpha)
            if n == 1:  # one frame = static -> PNG
                out = WORK / "static_png" / f"{sha[:16]}.png"
                # A PNG is copied as-is; anything else is decoded to RGBA and saved as PNG
                if fmt == "png": shutil.copyfile(WORK / "originals" / name, out)
                else: frames[0][0].save(out, "PNG")
                # Check: same size and, if it has transparency, identical RGBA pixels
                with Image.open(out) as o:
                    ok = o.size == (w, h) and (not alpha or o.convert("RGBA").tobytes() == frames[0][0].tobytes())
                r.update(classification="static", output_path=f"static_png/{out.name}", status="ok" if ok else "verify_failed")
            else:  # several frames = animated -> GIF
                out = WORK / "animated_gif" / f"{sha[:16]}.gif"
                if fmt == "gif":  # already a GIF: copy as-is
                    shutil.copyfile(WORK / "originals" / name, out); ok = True
                else:
                    # Convert, verify, and warn about what GIF cannot keep
                    semi, many = analyse(frames)
                    durs = to_gif(frames, loop, out)
                    ok, msg = verify_gif(out, w, h, n, durs, loop)
                    if not ok: notes.append(msg)
                    if semi: notes.append("LOSSY: semi-transparent pixels thresholded to 1-bit")
                    if many: notes.append("LOSSY: >256 colours per frame")
                    if any(d < 20 for _, d in frames): notes.append("LOSSY: frame delay <20ms")
                r.update(classification="animated", output_path=f"animated_gif/{out.name}", status="ok" if ok else "verify_failed")
        except Exception as e:  # a broken file must not stop the whole run
            r.update(classification=r["classification"] or "unknown", status="failed"); notes.append(repr(e))
        r["notes"] = "; ".join(notes)

    # Write the manifest and print a summary (class, status) -> count
    with open(WORK / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(Counter((r["classification"], r["status"]) for r in rows))


if __name__ == "__main__":
    sys.exit(main())
