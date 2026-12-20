#!/usr/bin/env python3
"""islami.ai video üretici: içerik kaydı -> TTS -> 9:16 MP4 (ücretsiz araçlar).
Kullanım: python build_video.py <id> [--no-tts]
Kaynak bilgisi (kaynak alanı) sadece content.json'da durur, videoya YAZILMAZ."""
import asyncio, json, math, random, re, subprocess, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
ROOT = Path(__file__).parent
OUT = ROOT / "out"
VOICE = "tr-TR-AhmetNeural"          # alternatif: tr-TR-EmelNeural
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
FONT_SMALL = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BRAND = "islami.ai"

def load(item_id):
    for it in json.loads((ROOT / "content.json").read_text(encoding="utf-8")):
        if it["id"] == item_id:
            return it
    sys.exit(f"içerik yok: {item_id}")

async def tts(text, path):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate="-8%").save(str(path))

def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())

def chunks(text, max_chars=55):
    """Önce noktalama sınırlarında böl, kısa parçaları birleştir, uzunları ortadan ikiye ayır."""
    clauses = [c.strip() for c in re.findall(r"[^.,;!?]+[.,;!?]?", text) if c.strip()]
    out = []
    for c in clauses:
        if out and len(out[-1]) + len(c) + 1 <= max_chars and not out[-1].endswith((".", "!", "?")):
            out[-1] += " " + c
        else:
            out.append(c)
    final = []
    for c in out:
        while len(c) > max_chars:
            w = c.split(); half = len(w) // 2
            final.append(" ".join(w[:half])); c = " ".join(w[half:])
        final.append(c)
    return final

def background():
    """Koyu yeşil-lacivert dikey degrade + ince altın çerçeve."""
    img = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(img)
    top, bot = (6, 32, 28), (3, 14, 22)
    for y in range(H):
        t = y / H
        px.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    px.rectangle([48, 48, W - 48, H - 48], outline=(176, 141, 70), width=3)
    return img

def frame(bg, line, alpha, t, total, kurgusal=False):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 66)
    lines = textwrap.wrap(line, width=22)
    lh = 100
    y0 = (H - lh * len(lines)) // 2
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    for i, l in enumerate(lines):
        w = td.textlength(l, font=f)
        td.text(((W - w) / 2, y0 + i * lh), l, font=f, fill=(244, 236, 214, int(255 * alpha)))
    img.paste(txt, (0, 0), txt)
    fs = ImageFont.truetype(FONT_SMALL, 38)
    d.text(((W - d.textlength(BRAND, font=fs)) / 2, H - 170), BRAND, font=fs, fill=(176, 141, 70))
    if kurgusal:
        k = "kurgusal hikâye"
        d.text(((W - d.textlength(k, font=fs)) / 2, 120), k, font=fs, fill=(150, 150, 140))
    d.rectangle([48, H - 52, 48 + (W - 96) * t / total, H - 48], fill=(176, 141, 70))  # ilerleme çizgisi
    return img

def main():
    item = load(sys.argv[1])
    if not item.get("dogrulandi"):
        sys.exit("Bu içerik doğrulanmadı (dogrulandi=false), üretilmiyor.")
    OUT.mkdir(exist_ok=True)
    voice = OUT / f"{item['id']}.mp3"
    if "--no-tts" in sys.argv:   # sadece görsel test: sessiz ses
        n = max(8, len(item["metin"]) / 14)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=44100:cl=mono", "-t", str(n), "-q:a", "9", str(voice)], check=True)
    else:
        asyncio.run(tts(item["metin"], voice))
    dur = duration(voice) + 1.5            # sonda kısa nefes payı
    parts = chunks(item["metin"])
    weights = [len(p) for p in parts]
    starts, acc = [], 0.4
    for wgt in weights:
        starts.append(acc); acc += (dur - 1.9) * wgt / sum(weights)
    bg = background()
    video = OUT / f"{item['id']}_gorsel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(video)],
                          stdin=subprocess.PIPE)
    for n in range(int(dur * FPS)):
        t = n / FPS
        idx = max(i for i, s in enumerate(starts) if s <= t) if t >= starts[0] else None
        if idx is None:
            line, alpha = "", 0
        else:
            line = parts[idx]
            alpha = min(1, (t - starts[idx]) / 0.25)
        ff.stdin.write(frame(bg, line, alpha, t, dur, item["tur"] == "hikaye").tobytes())
    ff.stdin.close(); ff.wait()
    # ses + (varsa) müzik
    musics = sorted((ROOT / "assets/music").glob("*.mp3"))
    final = OUT / f"{item['id']}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(voice)]
    if musics:
        cmd += ["-stream_loop", "-1", "-i", str(random.choice(musics)),
                "-filter_complex", "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-shortest", str(final)]
    subprocess.run(cmd, check=True)
    caption = f"{item['metin']}\n\n#islami #ayet #hadis #dua"
    (OUT / f"{item['id']}.txt").write_text(caption, encoding="utf-8")
    print("hazır:", final)

if __name__ == "__main__":
    main()
