# -*- coding: utf-8 -*-
"""两格一页排版：1080x1920，上下各一格，图下配文。

一页只放 2 格，每格仍是 1080 宽，所以正文能做到 40 号（手机屏显约 15px），
和小红书/抖音单页版一样清楚；代价只是画面高度减半。
"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT_REG = r"C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = r"C:/Windows/Fonts/msyhbd.ttc"
PAPER = (247, 245, 239)
INK = (26, 25, 23)
VERMILION = (216, 69, 43)
MUTED = (140, 136, 128)

W, H = 1080, 1920
M = 40
HEAD_H = 180
IMG_H = 700
TXT_H = 140
GAP = 20
BODY = 36
LH = 54
TXT_X = 60          # 正文左边界，跟标题对齐

NO_START = "，。、；：？！）」』】》”’%·…"
NO_END = "（「『【《“‘"


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def split_two(path):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    my = h // 2
    top = img.crop((0, 0, w, my))
    bot = img.crop((0, my, w, h))
    # 擦掉右下角「AI生成」水印
    bw, bh = bot.size
    cut = int(bh * 0.10)
    y = bh - cut
    band = bot.crop((0, y - 36, bw, y))
    filler = band.resize((bw, cut + 36), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    p = bot.copy()
    p.paste(filler, (0, y - 36))
    return top, p


def place(img, w, h):
    tw, th = img.size
    s = max(w / tw, h / th)
    nw, nh = max(1, int(tw * s)), max(1, int(th * s))
    im = img.resize((nw, nh), Image.LANCZOS)
    return im.crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))


def wrap(d, text, font, maxw):
    safe = maxw - font.size * 0.7
    lines, cur = [], ""
    for ch in text:
        t = cur + ch
        if cur and (ch in NO_START or cur[-1] in NO_END):
            cur = t
            continue
        if d.textlength(t, font=font) <= safe or not cur:
            cur = t
        else:
            lines.append(cur); cur = ch
    if cur:
        lines.append(cur)
    return lines


def build(spec, sheet, outdir, idx, total):
    top, bot = split_two(sheet)
    # 页面底色直接取画纸的纸色，否则每一格会露出一块色差方框
    patch = top.crop((4, 4, 34, 34)).resize((1, 1), Image.BOX).getpixel((0, 0))
    page = Image.new("RGB", (W, H), patch)
    d = ImageDraw.Draw(page)

    d.rectangle([M, 44, M + 9, 44 + 54], fill=VERMILION)
    ts = 50
    while ts > 24 and d.textlength(spec["title"], font=f(ts, True)) > W - 2 * M - 40:
        ts -= 2
    d.text((M + 30, 40), spec["title"], font=f(ts, True), fill=INK)
    if spec.get("subtitle"):
        ss = 23
        while ss > 16 and d.textlength(spec["subtitle"], font=f(ss)) > W - 2 * M - 40:
            ss -= 1
        d.text((M + 30, 102), spec["subtitle"], font=f(ss), fill=MUTED)

    for k, (pic, p) in enumerate(zip([top, bot], spec["panels"][idx * 2: idx * 2 + 2])):
        y = HEAD_H + k * (IMG_H + TXT_H + GAP)
        page.paste(place(pic, W, IMG_H), (0, y))

        ty = y + IMG_H + 18
        d.rectangle([M, ty + 6, M + 6, ty + 40], fill=VERMILION if p.get("accent") else (198, 193, 184))
        body = f(BODY)
        lines = wrap(d, p["text"], body, W - TXT_X - 36)
        if LH * len(lines) > TXT_H - 20:
            print(f"警告：第 {idx * 2 + k + 1} 格排不下（{len(lines)} 行）")
        for i, line in enumerate(lines):
            d.text((TXT_X, ty + i * LH), line, font=body,
                   fill=VERMILION if p.get("accent") else INK)

    d.text((W - M, H - 36), f"{idx + 1} / {total}", font=f(20), fill=MUTED, anchor="ra")
    if spec.get("footer"):
        d.text((M, H - 36), spec["footer"], font=f(20), fill=MUTED)

    name = spec.get("name", "漫画")
    path = os.path.join(outdir, f"{name}_两格_{idx + 1:02d}.png")
    page.save(path)
    print("saved:", path)


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = spec["outdir"]
    total = (len(spec["panels"]) + 1) // 2
    for i, sheet in enumerate(sys.argv[2:]):
        build(spec, sheet, outdir, i, total)


if __name__ == "__main__":
    main()
