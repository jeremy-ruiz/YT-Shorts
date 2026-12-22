"""Phone overlays (notification banner, chat screen) as transparent 1080x1920 PNGs, drawn with Pillow."""

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FONT_DIR = "/usr/share/fonts/truetype/dejavu/"


def font(size, bold=False):
    return ImageFont.truetype(FONT_DIR + ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"), size)


def _shadowed(card, box, radius, blur=18, alpha=140):
    """Paste a soft drop shadow for a rounded rectangle onto the full-frame layer `card`."""
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(sh)
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0 + 10, x1, y1 + 14), radius, fill=(0, 0, 0, alpha))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(card, sh)


def _wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def plain(text):
    """DejaVu has no emoji: drop them (and the variation selector) instead of drawing empty boxes."""
    import re
    return re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D]", "", str(text)).strip()


def notification(app, text, sub=None, path="notification.png"):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x0, x1, y0 = 60, W - 60, 170
    probe = ImageDraw.Draw(img)
    body_f, app_f, sub_f = font(46, True), font(32), font(34, True)
    text = plain(text)
    lines = _wrap(probe, text, body_f, x1 - x0 - 200)
    sub_lines = _wrap(probe, plain(sub), sub_f, x1 - x0 - 200) if sub else []
    h = 70 + 58 * len(lines) + 44 * len(sub_lines) + (6 if sub_lines else 0) + 40
    box = (x0, y0, x1, y0 + h)
    img = _shadowed(img, box, 44)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 44, fill=(30, 30, 36, 235), outline=(255, 255, 255, 40), width=2)
    # app icon
    ix, iy = x0 + 36, y0 + 36
    d.rounded_rectangle((ix, iy, ix + 104, iy + 104), 26, fill=(225, 40, 80, 255))
    d.text((ix + 52, iy + 52), "S", font=font(62, True), fill="white", anchor="mm")
    tx = ix + 136
    d.text((tx, y0 + 34), app.upper(), font=app_f, fill=(190, 190, 200, 255))
    d.text((x1 - 40, y0 + 34), "now", font=app_f, fill=(150, 150, 160, 255), anchor="ra")
    y = y0 + 80
    for ln in lines:
        d.text((tx, y), ln, font=body_f, fill="white")
        y += 58
    for k, ln in enumerate(sub_lines):
        d.text((tx, y + 6 + 44 * k), ln, font=sub_f, fill=(255, 90, 90, 255))
    img.save(path)
    return path


def chat(sender, messages, path="chat.png"):
    """messages: list of [who, text], who = 'them' or 'me'."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pw = int(W * 0.78)
    x0 = (W - pw) // 2
    probe = ImageDraw.Draw(img)
    msg_f = font(44)
    bubble_max = pw - 170
    rendered = []
    for who, text in messages:
        lines = _wrap(probe, plain(text), msg_f, bubble_max - 60)
        bw = max(probe.textlength(ln, font=msg_f) for ln in lines) + 60
        rendered.append((who, lines, bw, 54 * len(lines) + 40))
    body_h = sum(r[3] + 22 for r in rendered)
    ph = 190 + body_h + 150
    y0 = int(H * 0.30) - 40
    box = (x0, y0, x0 + pw, y0 + ph)
    img = _shadowed(img, box, 56, blur=28, alpha=170)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box, 56, fill=(14, 14, 18, 250), outline=(70, 70, 80, 255), width=6)
    # header
    d.rounded_rectangle((x0 + 6, y0 + 6, x0 + pw - 6, y0 + 170), 50, fill=(28, 28, 34, 255))
    d.rectangle((x0 + 6, y0 + 110, x0 + pw - 6, y0 + 170), fill=(28, 28, 34, 255))
    cx = x0 + pw // 2
    unknown = sender.lower() in ("unknown", "unknown number")
    av = (110, 110, 120, 255) if unknown else (20, 140, 140, 255)
    d.ellipse((cx - 36, y0 + 26, cx + 36, y0 + 98), fill=av)
    d.text((cx, y0 + 62), "?" if unknown else sender[0].upper(), font=font(40, True), fill="white", anchor="mm")
    d.text((cx, y0 + 132), "Unknown number" if unknown else plain(sender), font=font(32, True), fill="white", anchor="mm")
    d.line((x0 + 6, y0 + 172, x0 + pw - 6, y0 + 172), fill=(60, 60, 70, 255), width=2)
    y = y0 + 200
    for who, lines, bw, bh in rendered:
        if who == "me":
            bx1 = x0 + pw - 40
            bx0 = bx1 - bw
            fill, col = (10, 120, 255, 255), "white"
        else:
            bx0 = x0 + 40
            bx1 = bx0 + bw
            fill, col = (58, 58, 64, 255), "white"
        d.rounded_rectangle((bx0, y, bx1, y + bh), 34, fill=fill)
        ty = y + 20
        for ln in lines:
            d.text((bx0 + 30, ty), ln, font=msg_f, fill=col)
            ty += 54
        y += bh + 22
    # input bar
    d.rounded_rectangle((x0 + 30, y0 + ph - 110, x0 + pw - 30, y0 + ph - 40), 35, outline=(80, 80, 90, 255), width=3)
    d.text((x0 + 64, y0 + ph - 75), "Message", font=font(32), fill=(120, 120, 130, 255), anchor="lm")
    img.save(path)
    return path


def render(spec, path):
    if spec["type"] == "notification":
        return notification(spec.get("app", "app"), spec["text"], spec.get("sub"), path)
    if spec["type"] == "chat":
        return chat(spec.get("from", "unknown"), spec["messages"], path)
    raise ValueError(f"unknown overlay type {spec['type']}")


if __name__ == "__main__":  # quick visual check
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
    notification("bh.secrets", "BREAKING: Milo is MOVING AWAY lol", "posted from: Student Council laptop", f"{out}/n.png")
    chat("unknown", [["them", "Send me $500 by Friday."], ["them", "Or everyone finds out your BIGGEST secret."]], f"{out}/c.png")
