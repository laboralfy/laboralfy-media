"""Laboralfy · vídeo vertical con voz en off a partir de un guion JSON.

Uso:  python3 render_voz.py guion.json voz.mp3 salida.mp4 [palabras.json]
      (salida .jpg = un fotograma por escena para revisar; palabras.json = lista {"text","start","end"} de ElevenLabs.
       Cada escena se queda con tantas palabras como tenga su "say", así que say debe coincidir con el texto leído.)

guion.json:
{
  "tag": "ASÍ FUNCIONA",                      # etiqueta arriba a la derecha
  "scenes": [
    {"say": "Texto que lee la voz (Laboralfai)",
     "caption": "(opcional) texto del subtítulo; por defecto say con Laboralfai→Laboralfy",
     "hl": ["palabras", "resaltadas"],          # en el subtítulo
     "title": ["Línea con *palabra* azul", "otra línea"],
     "visual": {...}}                           # ver tipos abajo
  ]
}
Tipos de visual:
  {"type":"flow","items":[{"icon":"empresa|engranaje|check|reloj|candado|lupa|doc|chat|calendario|nube|usuarios|x","label":"..","sub":".."}]}  (2-3 filas con flechas)
  {"type":"card","kicker":"..","big":"14","line1":"..","line2":".."}
  {"type":"checks","items":["..",".."],"color":"green|blue|navy","icon":"check|x"}
  {"type":"chat","items":["..",".."],"strike":true}
  {"type":"portal","fields":["Nombre","DNI/NIE","Fecha de alta"],"button":"Enviar a la asesoría"}
  {"type":"end"}   (tarjeta de cierre de marca)
La última escena suele llevar {"type":"end"}.
Los tiempos se calculan solos: se detectan los silencios de la voz y cada escena se ajusta a su frase.
"""
import subprocess, sys, json, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 720, 1280, 30
INTER = "/usr/share/fonts/opentype/inter/"
def F(sz, w="Bold"): return ImageFont.truetype(INTER + f"Inter-{w}.otf", sz)
NAVY = (7, 38, 84); BLUE = (8, 98, 187); LBLUE = (232, 241, 251); MBLUE = (75, 161, 208)
GREEN = (46, 168, 74); WHITE = (255, 255, 255); GREY = (96, 110, 130); LINE = (214, 226, 240); RED = (205, 60, 60)
COL = {"green": GREEN, "blue": BLUE, "navy": NAVY}
D0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
def tl(s, f): return D0.textlength(s, font=f)
def ctext(d, cx, y, s, font, fill): d.text((cx - tl(s, font) / 2, y), s, font=font, fill=fill)

def shadowed(img, r=14, off=8, a=40):
    pad = r * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((7, 38, 84, 255), (pad, pad + off), img.split()[3].point(lambda v: v * a // 255))
    out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(r)))
    out.alpha_composite(img, (pad, pad)); return out

def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if tl(t, font) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

# ---------- logo ----------
def logo(s=1.0):
    w = int(300 * s); h = int(64 * s)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((4 * s, 4 * s, 70 * s, 50 * s), int(6 * s), outline=BLUE, width=max(2, int(5 * s)))
    d.rounded_rectangle((0, 50 * s, 74 * s, 58 * s), int(3 * s), fill=BLUE)
    d.ellipse((22 * s, 12 * s, 36 * s, 26 * s), fill=BLUE)
    d.pieslice((14 * s, 27 * s, 44 * s, 57 * s), 180, 360, fill=BLUE)
    d.line((44 * s, 34 * s, 50 * s, 41 * s, 64 * s, 26 * s), fill=GREEN, width=max(2, int(5 * s)), joint="curve")
    d.text((92 * s, 8 * s), "LABORALFY", font=F(int(34 * s), "ExtraBold"), fill=BLUE)
    return im

# ---------- icons (drawn on a circle) ----------
def icon(name, size=110, bg=BLUE):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size - 1, size - 1), fill=bg)
    c = size / 2; u = size / 110; wt = max(3, int(6 * u)); Wc = WHITE
    if name == "empresa":
        d.rectangle((c - 26 * u, c - 30 * u, c + 6 * u, c + 30 * u), outline=Wc, width=wt)
        d.rectangle((c + 6 * u, c - 6 * u, c + 28 * u, c + 30 * u), outline=Wc, width=wt)
        for yy in (-18, -4, 10):
            for xx in (-18, -6): d.rectangle((c + xx * u, c + yy * u, c + (xx + 6) * u, c + (yy + 6) * u), fill=Wc)
    elif name == "engranaje":
        import math
        for k in range(8):
            a = k * math.pi / 4
            x, y = c + 30 * u * math.cos(a), c + 30 * u * math.sin(a)
            d.ellipse((x - 9 * u, y - 9 * u, x + 9 * u, y + 9 * u), fill=Wc)
        d.ellipse((c - 28 * u, c - 28 * u, c + 28 * u, c + 28 * u), fill=Wc)
        d.ellipse((c - 11 * u, c - 11 * u, c + 11 * u, c + 11 * u), fill=bg)
    elif name == "check":
        d.line((c - 24 * u, c + 2 * u, c - 6 * u, c + 20 * u, c + 26 * u, c - 18 * u), fill=Wc, width=int(11 * u), joint="curve")
    elif name == "x":
        d.line((c - 20 * u, c - 20 * u, c + 20 * u, c + 20 * u), fill=Wc, width=int(11 * u))
        d.line((c - 20 * u, c + 20 * u, c + 20 * u, c - 20 * u), fill=Wc, width=int(11 * u))
    elif name == "reloj":
        d.ellipse((c - 32 * u, c - 32 * u, c + 32 * u, c + 32 * u), outline=Wc, width=wt)
        d.line((c, c, c, c - 20 * u), fill=Wc, width=wt); d.line((c, c, c + 15 * u, c + 8 * u), fill=Wc, width=wt)
    elif name == "candado":
        d.rounded_rectangle((c - 26 * u, c - 4 * u, c + 26 * u, c + 32 * u), int(6 * u), fill=Wc)
        d.arc((c - 18 * u, c - 34 * u, c + 18 * u, c + 6 * u), 180, 360, fill=Wc, width=wt)
        d.line((c - 18 * u, c - 14 * u, c - 18 * u, c - 2 * u), fill=Wc, width=wt); d.line((c + 18 * u, c - 14 * u, c + 18 * u, c - 2 * u), fill=Wc, width=wt)
        d.ellipse((c - 5 * u, c + 8 * u, c + 5 * u, c + 18 * u), fill=bg)
    elif name == "lupa":
        d.ellipse((c - 28 * u, c - 28 * u, c + 10 * u, c + 10 * u), outline=Wc, width=wt)
        d.line((c + 6 * u, c + 6 * u, c + 28 * u, c + 28 * u), fill=Wc, width=int(10 * u))
    elif name == "doc":
        d.rounded_rectangle((c - 22 * u, c - 30 * u, c + 22 * u, c + 30 * u), int(5 * u), outline=Wc, width=wt)
        for yy in (-14, -2, 10): d.line((c - 12 * u, c + yy * u, c + 12 * u, c + yy * u), fill=Wc, width=max(2, int(4 * u)))
    elif name == "chat":
        d.rounded_rectangle((c - 30 * u, c - 24 * u, c + 30 * u, c + 16 * u), int(12 * u), fill=Wc)
        d.polygon([(c - 18 * u, c + 12 * u), (c - 24 * u, c + 30 * u), (c - 2 * u, c + 14 * u)], fill=Wc)
        for xx in (-14, 0, 14): d.ellipse((c + (xx - 4) * u, c - 8 * u, c + (xx + 4) * u, c), fill=bg)
    elif name == "calendario":
        d.rounded_rectangle((c - 28 * u, c - 24 * u, c + 28 * u, c + 28 * u), int(6 * u), outline=Wc, width=wt)
        d.rectangle((c - 28 * u, c - 24 * u, c + 28 * u, c - 10 * u), fill=Wc)
        for xx in (-14, 0, 14):
            for yy in (0, 14): d.rectangle((c + (xx - 4) * u, c + (yy - 2) * u, c + (xx + 4) * u, c + (yy + 6) * u), fill=Wc)
    elif name == "nube":
        for (x0, y0, r) in ((-14, 4, 16), (8, -6, 20), (22, 8, 13)): d.ellipse((c + (x0 - r) * u, c + (y0 - r) * u, c + (x0 + r) * u, c + (y0 + r) * u), fill=Wc)
        d.rectangle((c - 14 * u, c + 4 * u, c + 22 * u, c + 20 * u), fill=Wc)
    elif name == "usuarios":
        for xx, s in ((-14, 1), (14, 1)):
            d.ellipse((c + (xx - 9) * u, c - 26 * u, c + (xx + 9) * u, c - 8 * u), fill=Wc)
            d.pieslice((c + (xx - 17) * u, c - 4 * u, c + (xx + 17) * u, c + 30 * u), 180, 360, fill=Wc)
    return im

# ---------- visuals ----------
def v_flow(v):
    items = v["items"]; n = len(items); rowh = 150; w = 600; h = n * rowh + (n - 1) * 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, it in enumerate(items):
        y = i * (rowh + 40)
        d.rounded_rectangle((0, y, w, y + rowh), 26, fill=WHITE, outline=LINE, width=3)
        bg = GREEN if it.get("icon") == "check" else (NAVY if i == 1 and n == 3 else BLUE)
        im.alpha_composite(icon(it.get("icon", "doc"), 96, bg), (24, y + 27))
        lf = F(36, "ExtraBold"); sf = F(25, "Medium")
        d.text((144, y + 30), it["label"], font=lf, fill=NAVY)
        for k, ln in enumerate(wrap(it.get("sub", ""), sf, w - 170)[:2]): d.text((144, y + 78 + k * 32), ln, font=sf, fill=GREY)
        if i < n - 1:
            ax = 72; d.polygon([(ax - 14, y + rowh + 8), (ax + 14, y + rowh + 8), (ax, y + rowh + 32)], fill=BLUE)
    return shadowed(im)

def v_card(v):
    w, h = 560, 340; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, h), 30, fill=NAVY); d.rounded_rectangle((0, 0, 14, h), 7, fill=MBLUE)
    if v.get("kicker"): d.text((48, 36), v["kicker"], font=F(26, "SemiBold"), fill=(180, 205, 235))
    big = v.get("big", ""); bs = 150 if len(big) <= 3 else (110 if len(big) <= 5 else 80)
    bf = F(bs, "ExtraBold"); d.text((44, 80 + (150 - bs) // 2), big, font=bf, fill=WHITE)
    x = 44 + tl(big, bf) + 30
    if x > w - 140 or (v.get("line1") and x + tl(v["line1"], F(40, "Bold")) > w - 24): x = 48; y1 = 236
    else: y1 = 150
    if v.get("line1"): d.text((x, y1), v["line1"], font=F(40, "Bold"), fill=WHITE)
    if v.get("line2"):
        for k, ln in enumerate(wrap(v["line2"], F(28, "Medium"), w - x - 30)[:2]): d.text((x, y1 + 50 + k * 34), ln, font=F(28, "Medium"), fill=(180, 205, 235))
    return shadowed(im)

def pill(text, bg, ic="check", fs=30, maxw=600):
    f = F(fs); h = fs + 34; w = min(maxw, int(tl(text, f)) + 110)
    while tl(text, f) > w - 110 and fs > 20: fs -= 2; f = F(fs)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=bg)
    if ic:
        d.ellipse((20, h / 2 - 16, 52, h / 2 + 16), fill=WHITE)
        if ic == "check": d.line((28, h / 2, 34, h / 2 + 7, 45, h / 2 - 7), fill=bg, width=5)
        else: d.line((30, h / 2 - 6, 42, h / 2 + 6), fill=bg, width=5); d.line((30, h / 2 + 6, 42, h / 2 - 6), fill=bg, width=5)
    d.text((68 if ic else 28, h / 2 - fs * .62), text, font=f, fill=WHITE)
    return shadowed(im, 8, 4, 30)

def v_chat(v):
    items = v["items"]; f = F(28, "Medium"); w = 600
    im = Image.new("RGBA", (w, len(items) * 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, t in enumerate(items):
        y = i * 110; x0 = 0 if i % 2 == 0 else 80; bw = min(w - 80, int(tl(t, f)) + 60)
        d.rounded_rectangle((x0, y, x0 + bw, y + 80), 22, fill=(220, 248, 198) if i % 2 else WHITE, outline=LINE, width=2)
        d.text((x0 + 30, y + 22), t, font=f, fill=NAVY)
        if v.get("strike"): d.line((x0 + 20, y + 42, x0 + bw - 20, y + 42), fill=RED, width=5)
    return shadowed(im, 10, 5, 30)

def v_portal(v):
    nf = len(v.get("fields", [])); w, h = 470, 300 + nf * 84; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, h), 46, fill=NAVY); d.rounded_rectangle((16, 16, w - 16, h - 16), 34, fill=WHITE)
    d.rounded_rectangle((w / 2 - 50, 28, w / 2 + 50, 40), 6, fill=NAVY)
    lg = logo(0.62); im.alpha_composite(lg, (40, 62))
    d.text((40, 120), v.get("heading", "Nueva alta"), font=F(32, "ExtraBold"), fill=NAVY)
    y = 178
    for fl in v.get("fields", []):
        d.text((40, y), fl, font=F(20, "SemiBold"), fill=GREY)
        d.rounded_rectangle((40, y + 28, w - 40, y + 72), 12, fill=LBLUE, outline=LINE, width=2)
        d.rounded_rectangle((56, y + 44, 56 + 90 + (len(fl) * 7) % 120, y + 56), 6, fill=(190, 210, 235)); y += 84
    by = h - 104; d.rounded_rectangle((40, by, w - 40, by + 64), 32, fill=GREEN)
    ctext(d, w / 2, by + 16, v.get("button", "Enviar a la asesoría"), F(26, "Bold"), WHITE)
    return shadowed(im)

def v_end(v=None):
    w, h = 600, 420; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w, h), 34, fill=WHITE, outline=LINE, width=3)
    lg = logo(1.55); im.alpha_composite(lg, (int(w / 2 - lg.width / 2) + 4, 52))
    d.line((w / 2 - 60, 172, w / 2 + 60, 172), fill=GREEN, width=6)
    for i, s in enumerate(["Ellos introducen los datos.", "Laboralfy automatiza.", "Tú mantienes el control."]):
        ctext(d, w / 2, 206 + i * 46, s, F(32, "Bold" if i == 1 else "SemiBold"), BLUE if i == 1 else NAVY)
    ctext(d, w / 2, 358, "laboralfy.com", F(28, "Bold"), GREEN)
    return shadowed(im)

def title_img(lines, sz=62):
    f = F(sz, "ExtraBold"); lh = int(sz * 1.14)
    toks = [[(w.strip("*"), w.startswith("*") or w.endswith("*")) for w in ln.split()] for ln in lines]
    w = int(max(sum(tl(a + " ", f) for a, _ in ln) for ln in toks)) + 10
    while w > W - 90 and sz > 40: return title_img(lines, sz - 4)
    im = Image.new("RGBA", (w, lh * len(toks) + 18), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, ln in enumerate(toks):
        x = 0
        for a, c in ln: d.text((x, i * lh), a, font=f, fill=BLUE if c else NAVY); x += tl(a + " ", f)
    return im

# ---------- background ----------
def make_bg():
    bg = Image.new("RGBA", (W, H), WHITE); d = ImageDraw.Draw(bg)
    d.ellipse((380, 560, 960, 1140), fill=(243, 248, 254)); d.ellipse((-260, 300, 220, 780), fill=(246, 250, 255))
    for x in range(40, W, 34):
        for y in range(1150, 1230, 34): d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(228, 236, 246))
    return bg

def ease_out_back(p): c1 = 1.4; c3 = c1 + 1; return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2
def ease_out(p): return 1 - (1 - p) ** 3

class El:
    def __init__(s, img, x, y, t_in, t_out, mode="pop", anchor="c"):
        s.img, s.x, s.y, s.t_in, s.t_out, s.mode, s.anchor = img, x, y, t_in, t_out, mode, anchor
    def draw(s, fr, t):
        if t < s.t_in or (s.t_out is not None and t >= s.t_out + 0.3): return
        pin = min(1, (t - s.t_in) / 0.45); al = min(1, (t - s.t_in) / 0.25); sc = 1; x, y = s.x, s.y
        if s.mode == "pop": sc = max(.01, ease_out_back(pin))
        else: y += 40 * (1 - ease_out(pin))
        if s.t_out is not None and t > s.t_out: q = (t - s.t_out) / 0.3; al *= 1 - q; y -= 20 * q
        im = s.img
        if abs(sc - 1) > .002: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if al < .999: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * al)))
        px = x if s.anchor == "l" else x - im.width / 2
        fr.alpha_composite(im, (int(px), int(y - im.height / 2)))

# ---------- timing from voice ----------
def silences(mp3):
    out = subprocess.run(["ffmpeg", "-i", mp3, "-af", "silencedetect=noise=-35dB:d=0.18", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3], capture_output=True, text=True).stdout)
    return list(zip(st, en)), dur

def speech_spans(sil, dur):
    spans, cur = [], 0.0
    for a, b in sil:
        if a > cur + 0.05: spans.append([cur, a])
        cur = b
    if dur > cur + 0.05: spans.append([cur, dur])
    if spans and spans[0][0] < 0.02: spans[0][0] = 0.02
    return spans

def assign(scenes, spans):
    """Reparte los tramos de voz entre escenas según la longitud del texto."""
    L = [len(s["say"]) for s in scenes]; tot = sum(L); talk = sum(b - a for a, b in spans)
    out, i = [], 0
    for k, n in enumerate(L):
        left = len(scenes) - k - 1
        target = talk * n / tot; got = []; acc = 0
        while i < len(spans) - left:
            a, b = spans[i]
            if got and acc + (b - a) / 2 > target: break
            got.append(spans[i]); acc += b - a; i += 1
        if k == len(L) - 1: got += spans[i:]; i = len(spans)
        out.append(got if got else [spans[min(i, len(spans) - 1)]])
    return out

# ---------- main ----------
def main(gpath, mp3, outp, wpath=None):
    G = json.load(open(gpath)); SC = G["scenes"]
    sil, vdur = silences(mp3); DUR = vdur + 1.4
    WORDS = json.load(open(wpath)) if wpath else None   # marcas de tiempo por palabra de ElevenLabs
    if WORDS:
        WORDS = [w for w in WORDS if w.get("type", "word") == "word"]
        parts, i = [], 0
        for k, sc in enumerate(SC):
            n = len(sc["say"].split()); ws = WORDS[i:i + n] if k < len(SC) - 1 else WORDS[i:]; i += n
            parts.append(ws)
        starts = [max(0, p[0]["start"] - 0.15) for p in parts]
    else:
        spans = speech_spans(sil, vdur); parts = assign(SC, spans)
        starts = [max(0, p[0][0] - 0.15) for p in parts]
    S = starts + [DUR]
    # captions
    chunks = []
    for sc, p in zip(SC, parts):
        cap = sc.get("caption") or sc["say"].replace("Laboralfai", "Laboralfy")
        words = cap.split(); hl = set(sc.get("hl", []))
        if WORDS:
            wt = [p[min(k, len(p) - 1)]["start"] for k in range(len(words))]
            p = [(p[0]["start"], p[-1]["end"])]
        else:
            tot_t = sum(b - a for a, b in p); wts = [len(w) + 2 for w in words]; tw = sum(wts)
            def at(frac):
                x = frac * tot_t
                for a, b in p:
                    if x <= b - a: return a + x
                    x -= b - a
                return p[-1][1]
            acc = 0; wt = []
            for x in wts: wt.append(at(acc / tw)); acc += x
        n = len(words); i = 0
        while i < n:
            j = min(n, i + 4)
            if n - j == 1: j = n
            while j > i + 1 and tl(" ".join(words[i:j]), F(36, "Bold")) > W - 140: j -= 1
            end = wt[j] if j < n else p[-1][1] + 0.3
            chunks.append((wt[i], end, [(words[k], wt[k], words[k].strip(".,:;¿?¡!") in hl) for k in range(i, j)])); i = j
    els = []
    for k, sc in enumerate(SC):
        a, b = S[k], S[k + 1]; v = sc.get("visual", {}); typ = v.get("type")
        last = k == len(SC) - 1
        tout = None if last else b - 0.15
        if sc.get("title"): els.append(El(title_img(sc["title"]), 50, 260, a + 0.05, tout, "rise", "l"))
        if typ == "flow": els.append(El(v_flow(v), W / 2, 700, a + .35, tout))
        elif typ == "card": els.append(El(v_card(v), W / 2, 640, a + .4, tout))
        elif typ == "chat": els.append(El(v_chat(v), W / 2, 650, a + .35, tout))
        elif typ == "portal": els.append(El(v_portal(v), W / 2, 690, a + .35, tout))
        elif typ == "end": els.append(El(v_end(), W / 2, 600 if sc.get("title") else 560, a + .2, None))
        elif typ == "checks":
            its = v["items"]; span = (b - a) * 0.8
            for i, s in enumerate(its):
                els.append(El(pill(s, COL.get(v.get("color", "green"), GREEN), v.get("icon", "check")), W / 2, 520 + i * 110, a + 0.35 + span * i / max(1, len(its)), tout))
    bg = make_bg(); LG = logo(0.75); CF = F(36, "Bold"); tag = G.get("tag", "ASÍ FUNCIONA")
    def frame(t):
        fr = bg.copy(); fr.alpha_composite(LG, (40, 46)); d = ImageDraw.Draw(fr)
        f = F(20, "Bold"); w = tl(tag, f)
        d.rounded_rectangle((W - 40 - w - 36, 50, W - 40, 88), 19, fill=LBLUE); d.text((W - 40 - w - 18, 57), tag, font=f, fill=BLUE)
        p = min(1, t / (DUR - 0.5)); d.rounded_rectangle((40, 1248, W - 40, 1254), 3, fill=LINE); d.rounded_rectangle((40, 1248, 40 + (W - 80) * p, 1254), 3, fill=BLUE)
        for e in els: e.draw(fr, t)
        d = ImageDraw.Draw(fr)
        for st, en, cw in chunks:
            if not (st <= t < en): continue
            widths = [tl(w, CF) for w, _, _ in cw]; sp = 12; tot = sum(widths) + sp * (len(cw) - 1) + 48
            x0 = (W - tot) / 2; y = 1060 + 8 * (1 - ease_out(min(1, (t - st) / 0.15)))
            d.rounded_rectangle((x0, y, x0 + tot, y + 66), 33, fill=NAVY); x = x0 + 24
            for (w, wt_, hl), ww in zip(cw, widths):
                on = t >= wt_; col = (120, 200, 255) if (hl and on) else (WHITE if on else (110, 135, 170))
                d.text((x, y + 12), w, font=CF, fill=col)
                if hl and on: d.rounded_rectangle((x, y + 54, x + ww, y + 58), 2, fill=GREEN)
                x += ww + sp
            break
        return fr.convert("RGB")
    if outp.endswith(".jpg"):  # previsualización: un fotograma por escena
        for k in range(len(SC)): frame(min(DUR - .1, S[k + 1] - 0.35)).save(outp.replace(".jpg", f"_{k}.jpg"), quality=88)
        print("escenas:", [round(x, 2) for x in S]); return
    tmp = outp + ".v.mp4"
    pr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): pr.stdin.write(frame(i / FPS).tobytes())
    pr.stdin.close(); pr.wait()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", mp3, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,apad", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", outp], check=True)
    subprocess.run(["rm", "-f", tmp]); print("ok", outp, round(DUR, 2), "s; escenas:", [round(x, 2) for x in S])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
