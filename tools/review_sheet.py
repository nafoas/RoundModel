"""One review sheet per report: everything the owner is asked to look at, on one page (owner, 2026-12-08: "Can
you compile a sheet of everything you want me to look at more specifically, in the future, so that I don't need to
dig for it?").

Each item is numbered as in the message that goes with it, says what is being asked and what each answer would do,
and shows each place: where it is on him (a small picture of him, the place boxed), the close-up at full resolution
with the result outlined on the photo, and the same close-up without lines. Only him is ever shown (public repo).

    from review_sheet import build, view, swatch
    build("title", ["line", ...], [dict(title=..., ask=..., views=[view(...)], swatches=[...],
                                        pictures=[(path, "caption"), ...])], path)
  pictures: a finished picture (a map, a sheet of crops) shown at its own size, only shrunk if wider than the page.
"""
from __future__ import annotations

import textwrap
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

WIDTH = 1800
PAD = 24
PAGE_H = 7900                        # the chat shrinks any picture taller than 8000 px: longer sheets become pages
CONTEXT_H = 240                      # the small picture of him
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def font(size, bold=False):
    try:
        return ImageFont.truetype(str(FONT_DIR / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)
    except OSError:
        return ImageFont.load_default(size=size)


def view(photo, box, marks=(), scale=3, label="", plain=True, context=True, numbers=()):
    """One place on him: photo key (pixel_models), box (x0, y0, x1, y1) in its pixels, marks: (mask, rgb, name) drawn
    as outlines on the photo. plain: also show the close-up without lines. context: the small picture of him.
    numbers: (x, y, text) written beside a spot on the outlined close-up (photo pixels), to match the text."""
    return dict(photo=photo, box=tuple(int(v) for v in box), marks=list(marks), scale=scale, label=label, plain=plain,
                context=context, numbers=list(numbers))


def swatch(rgb, label):
    return dict(rgb=tuple(int(v) for v in rgb), label=label)


def _text(draw, xy, text, size, width_px, bold=False, fill=(0, 0, 0)):
    """Wrapped text; returns the height used."""
    f = font(size, bold)
    chars = max(20, int(width_px / (size * 0.55)))
    y = xy[1]
    for para in text.split("\n"):
        for line in textwrap.wrap(para, chars) or [""]:
            draw.text((xy[0], y), line, font=f, fill=fill)
            y += int(size * 1.3)
    return y - xy[1]


def _outlined(crop, sub_marks, sc):
    over = np.kron(crop, np.ones((sc, sc, 1), np.uint8))
    for mask, col, _ in sub_marks:
        mk = np.kron(mask.astype(np.uint8), np.ones((sc, sc), np.uint8)).astype(bool)
        edge = mk & ~ndi.binary_erosion(mk)
        edge = ndi.binary_dilation(edge)                                  # 2 px lines: easy to see
        over[edge] = col
    return over


def _view_image(v, photos):
    import pixel_models as px
    if v["photo"] not in photos:
        m = px.load(v["photo"])
        photos[v["photo"]] = np.where(m["mask"][..., None], m["rgb"], 255).astype(np.uint8)   # only him
    rgb = photos[v["photo"]]
    H, W = rgb.shape[:2]
    x0, y0, x1, y1 = v["box"]
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    sc = v["scale"]
    crop = rgb[y0:y1, x0:x1]
    marks = [(m[y0:y1, x0:x1], col, name) for m, col, name in v["marks"]]
    over = Image.fromarray(_outlined(crop, marks, sc))
    dn = ImageDraw.Draw(over)
    placed = []                                                        # labels never cover each other
    for x, y, t in v.get("numbers", []):
        sx, sy = (x - x0) * sc, (y - y0) * sc
        bw, bh = 9 * len(str(t)) + 8, 20
        for dx, dy in [(6, -22), (6, 4), (-bw - 6, -22), (-bw - 6, 4), (6, -48), (6, 30), (-bw - 6, -48),
                       (-bw - 6, 30), (32, -22), (32, 4), (-bw - 32, -22), (-bw - 32, 4), (6, -74), (6, 56)]:
            px_ = min(max(sx + dx, 0), over.width - bw - 1); py_ = min(max(sy + dy, 0), over.height - bh - 1)
            r = (px_ - 2, py_ - 2, px_ + bw + 2, py_ + bh + 2)
            if not any(r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3] for q in placed):
                break
        placed.append(r)
        cx, cy = min(max(sx, px_), px_ + bw), min(max(sy, py_), py_ + bh)   # nearest point of the label to its spot
        if abs(cx - sx) + abs(cy - sy) > 10:                           # moved away: a line to show which spot
            dn.line([sx, sy, cx, cy], fill=(0, 0, 0), width=1)
        dn.ellipse([sx - 3, sy - 3, sx + 3, sy + 3], fill=(0, 0, 0), outline=(255, 255, 255))   # the spot itself
        dn.rectangle([px_, py_, px_ + bw, py_ + bh], fill=(255, 255, 255), outline=(0, 0, 0))
        dn.text((px_ + 4, py_ + 1), str(t), font=font(15, True), fill=(0, 0, 0))
    # where it is on him
    ys, xs = np.nonzero((rgb < 255).any(2))
    cy0, cy1, cx0, cx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    ctx = Image.fromarray(rgb[cy0:cy1, cx0:cx1])
    s = CONTEXT_H / ctx.height
    ctx = ctx.resize((max(1, int(ctx.width * s)), CONTEXT_H), Image.LANCZOS)
    d = ImageDraw.Draw(ctx)
    d.rectangle([(x0 - cx0) * s - 2, (y0 - cy0) * s - 2, (x1 - cx0) * s + 2, (y1 - cy0) * s + 2],
                outline=(230, 0, 0), width=3)
    parts = ([ctx] if v["context"] else []) + [over] + ([Image.fromarray(np.kron(crop, np.ones((sc, sc, 1), np.uint8)))]
                                            if v["plain"] else [])
    w = sum(p.width for p in parts) + 12 * (len(parts) - 1)
    cap = f"{v['label']}  photo {v['photo']}, x {x0}-{x1}, y {y0}-{y1}, close-up x{sc}: outlined | without lines" \
        if v["plain"] else f"{v['label']}  photo {v['photo']}, x {x0}-{x1}, y {y0}-{y1}, close-up x{sc}, outlined"
    head = _text(ImageDraw.Draw(Image.new("RGB", (10, 10))), (0, 0), cap, 16, w) + 8   # wrapped to the view's width
    h = max(p.height for p in parts) + head
    im = Image.new("RGB", (w, h), "white")
    x = 0
    for p in parts:
        im.paste(p, (x, head)); x += p.width + 12
    _text(ImageDraw.Draw(im), (0, 2), cap, 16, w, fill=(60, 60, 60))
    if im.width > WIDTH - 2 * PAD:                                     # never wider than the page
        s = (WIDTH - 2 * PAD) / im.width
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    return im


def _item_image(n, item, photos):
    views = [_view_image(v, photos) for v in item.get("views", [])]
    rows, row, w = [], [], 0                                           # views flow left to right
    for im in views:
        if row and w + im.width > WIDTH - 2 * PAD:
            rows.append(row); row, w = [], 0
        row.append(im); w += im.width + 30
    if row:
        rows.append(row)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    text_h = _text(probe, (0, 0), item["ask"], 21, WIDTH - 2 * PAD)
    legend = []
    for v in item.get("views", []):
        for _, col, name in v["marks"]:
            if (col, name) not in legend:
                legend.append((col, name))
    sw = item.get("swatches", [])
    pics = []
    for path, cap in item.get("pictures", []):
        pic = Image.open(path).convert("RGB")
        if pic.width > WIDTH - 2 * PAD:                                # never wider than the page
            s_ = (WIDTH - 2 * PAD) / pic.width
            pic = pic.resize((int(pic.width * s_), int(pic.height * s_)), Image.LANCZOS)
            cap += f" (shown at {s_:.0%})"
        pics.append((pic, cap, _text(probe, (0, 0), cap, 18, WIDTH - 2 * PAD) + 6))
    h = PAD + 40 + text_h + 14 + (30 * len(legend) + 10 if legend else 0) + \
        sum(max(i.height for i in r) + 24 for r in rows) + sum(p.height + ch + 24 for p, _, ch in pics) + \
        (190 if sw else 0) + PAD
    im = Image.new("RGB", (WIDTH, h), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, WIDTH - 1, h - 1], outline=(180, 180, 180), width=2)
    d.text((PAD, PAD), f"{n}. {item['title']}", font=font(30, True), fill=(0, 0, 0))
    y = PAD + 46
    y += _text(d, (PAD, y), item["ask"], 21, WIDTH - 2 * PAD) + 14
    for col, name in legend:
        d.rectangle([PAD, y + 4, PAD + 36, y + 22], outline=col, width=4)
        d.text((PAD + 48, y + 2), name, font=font(19), fill=(0, 0, 0))
        y += 30
    y += 10 if legend else 0
    for r in rows:
        x = PAD
        for v in r:
            im.paste(v, (x, y)); x += v.width + 30
        y += max(v.height for v in r) + 24
    for pic, cap, ch in pics:
        _text(d, (PAD, y), cap, 18, WIDTH - 2 * PAD, fill=(60, 60, 60))
        im.paste(pic, (PAD, y + ch)); y += pic.height + ch + 24
    x = PAD
    for s_ in sw:
        d.rectangle([x, y, x + 260, y + 140], fill=s_["rgb"], outline=(0, 0, 0))
        _text(d, (x, y + 146), s_["label"], 18, 300)
        x += 340
    return im


def build(title, lines, items, path):
    """The sheet: a heading (title, then each line: photos used, status), then each item, numbered from 1. A sheet
    taller than PAGE_H is split between items into pages (<path>_1.png, <path>_2.png, ...), each with the heading,
    so every page reaches the owner at full size. Returns the paths written."""
    photos = {}
    cards = [_item_image(i + 1, it, photos) for i, it in enumerate(items)]
    pages, cur, h = [], [], 0
    for c in cards:
        if cur and h + c.height + 16 > PAGE_H - 400:                  # 400: room for the heading
            pages.append(cur); cur, h = [], 0
        cur.append(c); h += c.height + 16
    pages.append(cur)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    for old in path.parent.glob(path.stem + "*.png"):                  # no stale pages from an earlier build
        old.unlink()
    out_paths = []
    for n, page in enumerate(pages):
        t = title if len(pages) == 1 else f"{title} (page {n + 1} of {len(pages)})"
        probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
        head_h = PAD + 50 + sum(_text(probe, (0, 0), ln, 21, WIDTH - 2 * PAD) + 6 for ln in lines) + PAD
        head = Image.new("RGB", (WIDTH, head_h), (245, 245, 240))
        d = ImageDraw.Draw(head)
        d.text((PAD, PAD), t, font=font(36, True), fill=(0, 0, 0))
        y = PAD + 54
        for ln in lines:
            y += _text(d, (PAD, y), ln, 21, WIDTH - 2 * PAD) + 6
        out = Image.new("RGB", (WIDTH, head.height + 8 + sum(c.height + 16 for c in page)), "white")
        out.paste(head, (0, 0))
        y = head.height + 8
        for c in page:
            out.paste(c, (0, y)); y += c.height + 16
        q = path if len(pages) == 1 else path.with_name(f"{path.stem}_{n + 1}{path.suffix}")
        out.save(q)
        out_paths.append(str(q.relative_to(Path(__file__).resolve().parents[1])) if q.is_absolute() else str(q))
    return out_paths
