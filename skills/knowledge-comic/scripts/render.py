#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""知识漫画排版器

输入：N 段文字（N 只能是 4 / 8 / 12）+ N 格无字画面（可来自整张 2x2 大图自动切）
输出：N 张 1080x1920 单页（抖音图文直接发）+ 1 张纵向长图

用法: python render.py spec.json
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_REG = r"C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = r"C:/Windows/Fonts/msyhbd.ttc"

PAPER = (247, 245, 239)
INK = (26, 25, 23)
VERMILION = (216, 69, 43)
MUTED = (150, 143, 130)

PAGE_W, PAGE_H = 1080, 1920       # 9:16 竖屏，抖音图文占满一屏
TEXT_H = 440                      # 底部文字区固定高度（固定才保证每页画面大小一致）
IMG_H = PAGE_H - TEXT_H
MARGIN = 64
TEXT_PAD_TOP = 56                 # 文字区上留白
FOOT_H = 76                       # 底部页码/落款占的高度

NO_LINE_START = "。，、；：？！）」』】》〉”’\"'—…·～%~,.;:?!)]}>"


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def wrap(draw, text, font, max_w):
    """按字符断行，中文友好；避头标点永远不落到下一行行首。

    碰到避头标点不能硬塞进上一行（连续几个标点会把行撑爆，或者下一行只剩标点），
    正确做法是把上一行最后 1-2 个字一起带到新行来。
    """
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        trial = cur + ch
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
            continue
        if ch in NO_LINE_START:
            k = len(cur)
            while k > 0 and cur[k - 1] in NO_LINE_START:
                k -= 1
            take = min(2, k)
            if take and len(cur) > take:
                lines.append(cur[:len(cur) - take])
                cur = cur[len(cur) - take:] + ch
            else:
                cur = trial
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def split_sheet(path):
    """切一张 2x2 四格图：直接等分成四个象限。

    出图时已经要求「不画边框 + 四块各自待在自己象限内」，所以等分就够。
    不要试图靠识别线条或内容包围盒去切——画里的墙、地平线也是长黑线，
    而且各格内容大小不同，按内容裁会导致四格尺寸不一、人物大小对不上。
    """
    img = Image.open(path).convert("RGB")
    W, H = img.size
    mx, my = W // 2, H // 2
    q = [img.crop((0, 0, mx, my)), img.crop((mx, 0, W, my)),
         img.crop((0, my, mx, H)), img.crop((mx, my, W, H))]
    # 「AI生成」水印只在整张的右下角，只擦第 4 格：切掉底部一条，再用
    # 上方的纸边拉伸补回来（纯色补会有接缝，纸是有渐变的）。
    w, h = q[3].size
    cut = int(h * 0.10)
    top = h - cut
    band = q[3].crop((0, top - 36, w, top))
    filler = band.resize((w, cut + 36), Image.BILINEAR).filter(
        ImageFilter.GaussianBlur(6))
    patched = q[3].copy()
    patched.paste(filler, (0, top - 36))
    q[3] = patched
    return q


def place(img, w, h):
    """等比铺满目标框，居中裁掉多出来的部分。

    图是 2:3、框是 1080:1480，只会裁掉上下各 4%，内容不会伤到。
    不做什么"按内容包围盒居中"——试过，图会缩成一块浮在纸色背景上，
    四周露出可见的方块边框，比不居中更难看。
    """
    tw, th = img.size
    scale = max(w / tw, h / th)
    nw, nh = max(1, int(tw * scale)), max(1, int(th * scale))
    im = img.resize((nw, nh), Image.LANCZOS)
    x0 = (nw - w) // 2
    y0 = (nh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def sheet_pool(spec):
    """把所有 sheets 切好，按 sheet 顺序拼成一条 4 格一条的流水线。"""
    pool = []
    for s in spec.get("sheets") or []:
        if not os.path.exists(s):
            raise SystemExit(f"找不到四格大图：{s}")
        pool.extend(split_sheet(s))
    return pool


def collect_panels(spec):
    """取画面：第 k 格 = sheets 流水线里第 k 格；panel.image 只覆盖它自己这一格。

    不能写成「跳过已有单图的格、把池子里的格依次填进去」——那样给第 3 格单独
    换一张图，后面每一格都会顶错一位（第 4 格显示第 5 格的画），而且一句提示
    都没有，交付出去才发现。所以严格按格序号对位，宁可浪费掉 sheet 里那一格。
    """
    panels = spec["panels"]
    pool = sheet_pool(spec)

    need = max([i for i, p in enumerate(panels) if not p.get("image")], default=-1)
    if len(pool) < need + 1:
        raise SystemExit(
            f"缺画面：共 {len(panels)} 格，需要 {need + 1} 个切片，"
            f"现在 sheets 只切出 {len(pool)} 个。每张四格图算 4 个。")

    imgs = []
    for i, p in enumerate(panels):
        if p.get("image"):
            path = p["image"]
            if not os.path.exists(path):
                raise SystemExit(f"第 {i + 1} 格找不到单图：{path}")
            im = Image.open(path).convert("RGB")
            W, H = im.size
            # 单图也带去水印，但最多切 90px，免得把画面内容切掉
            imgs.append(im.crop((0, 0, W, H - min(90, int(H * 0.08)))))
        else:
            imgs.append(pool[i])

    used = len([1 for p in panels if p.get("image")])
    if used and len(pool) > len(panels) - used:
        print(f"提示：{len(pool)} 个切片里用掉 {len(panels) - used} 个"
              f"（有 {used} 格用了单图，对应 sheet 格按对位规则空置）")
    return imgs


def layout_text(d, text, maxw, budget):
    """在给定高度里排下这段字：字号从 42 往下试。

    兜底：缩到 28 号还放不下，就按 28 号硬排并告警——宁可挤，不许溢出页面。
    """
    font, size, lines, lh = None, 42, [], 67
    for s in (42, 40, 38, 36, 34, 32, 30, 28):
        cand = f(s)
        ls = wrap(d, text, cand, maxw)
        line_h = int(s * 1.6)
        if all(d.textlength(l, font=cand) <= maxw for l in ls) and line_h * len(ls) <= budget:
            return cand, s, ls, line_h
        font, size, lines, lh = cand, s, ls, line_h
    return font, size, lines, lh


def build_page(idx, total, img, spec, panel, is_first):
    page = Image.new("RGB", (PAGE_W, PAGE_H), PAPER)
    d = ImageDraw.Draw(page)

    # 图区铺满整幅，不留纸边——图色和页面纸色本来就有细微差别，
    # 留一圈 16px 的边反而会露出一条色差线。
    page.paste(place(img, PAGE_W, IMG_H), (0, 0))
    d.rectangle([0, IMG_H - 3, PAGE_W, IMG_H], fill=INK)

    head_h = 0
    if is_first and spec.get("title"):
        head_h += 94
        if spec.get("subtitle"):
            head_h += 38

    avail = TEXT_H - TEXT_PAD_TOP - FOOT_H
    txt = panel.get("text", "")
    font, size, lines, lh = layout_text(d, txt, PAGE_W - 2 * MARGIN, avail - head_h)

    block_h = head_h + lh * len(lines)
    n = len(txt)
    # 字数规约写在 SKILL.md 里（18~40，目标 25），但只在文档里等于没约束——
    # 原来是按「字号缩到 34 以下」判断，而 40 字在 42 号下只要 2 行，永远不触发。
    # 所以直接按字数报，让它每次跑都能看见自己有没有越界。
    if n < 18:
        print(f"提示：第 {idx + 1} 格只有 {n} 字，偏空（规约 18~40，目标 25）")
    elif n > 40:
        print(f"提示：第 {idx + 1} 格 {n} 字，偏多（规约 18~40，目标 25）")
    if block_h > avail:
        print(f"警告：第 {idx + 1} 格 {n} 字排不下（{size} 号 {len(lines)} 行），"
              f"已硬排，建议压到 40 字以内")
    elif size < 34:
        print(f"提示：第 {idx + 1} 格字号缩到了 {size}，说明字还是太多")

    # 文字块在文字区垂直居中，但不越过页码
    y = IMG_H + TEXT_PAD_TOP + max(0, (avail - block_h) // 2)

    if is_first and spec.get("title"):
        title = spec["title"]
        tsize = 52
        while tsize > 30 and d.textlength(title, font=f(tsize, True)) > PAGE_W - 2 * MARGIN - 40:
            tsize -= 2
        d.rectangle([MARGIN, y + 12, MARGIN + 9, y + tsize + 14], fill=VERMILION)
        d.text((MARGIN + 30, y), title, font=f(tsize, True), fill=INK)
        y += 94
        if spec.get("subtitle"):
            sub = spec["subtitle"]
            ssize = 23
            while ssize > 17 and d.textlength(sub, font=f(ssize)) > PAGE_W - 2 * MARGIN - 40:
                ssize -= 1
            d.text((MARGIN + 30, y - 8), sub, font=f(ssize), fill=MUTED)
            y += 38

    accent = panel.get("accent", False)
    for k, line in enumerate(lines):
        d.text((MARGIN, y + k * lh), line, font=font,
               fill=VERMILION if accent else INK)

    num = f"{idx + 1} / {total}"
    nf = f(24)
    nw = d.textlength(num, font=nf)
    d.text((PAGE_W - MARGIN - nw, PAGE_H - 52), num, font=nf, fill=MUTED)

    if idx == total - 1 and spec.get("footer"):
        d.text((MARGIN, PAGE_H - 52), spec["footer"], font=f(20), fill=MUTED)

    return page


def main(spec_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    panels = spec.get("panels")
    if not panels:
        raise SystemExit("spec.json 里没有 panels")
    if len(panels) not in (4, 8, 12):
        raise SystemExit(f"格数只能是 4 / 8 / 12，现在是 {len(panels)}")

    empty = [i + 1 for i, p in enumerate(panels) if not str(p.get("text", "")).strip()]
    if empty:
        raise SystemExit(f"第 {empty} 格没有文案。每格都要有一句 18~40 字的话。")

    # 没指定 accent 就把最后一格标红——最后一格是命名句，本来就该红，
    # 忘了写的话复核时才发现，等于白跑一遍。
    if not any(p.get("accent") for p in panels):
        panels[-1]["accent"] = True
        print("提示：没指定 accent，已把最后一格（命名句）设为朱红")

    imgs = collect_panels(spec)
    total = len(panels)
    outdir = spec.get("outdir", "out")
    if not os.path.isabs(outdir):
        outdir = os.path.abspath(outdir)
        print(f"提示：outdir 不是绝对路径，按当前目录解析为 {outdir}")
    os.makedirs(outdir, exist_ok=True)
    stem = spec.get("name", "comic")

    pages = []
    for i, p in enumerate(panels):
        page = build_page(i, total, imgs[i], spec, p, i == 0)
        path = os.path.join(outdir, f"{stem}_{i + 1:02d}.png")
        page.save(path, "PNG")
        pages.append(page)
        print("saved:", path)

    # 纵向长图（存档用，缩一半免得文件太大）
    gap = 12
    sw = PAGE_W // 2
    sh = PAGE_H // 2
    long_h = sh * len(pages) + gap * (len(pages) - 1)
    long = Image.new("RGB", (sw, long_h), PAPER)
    y = 0
    for p in pages:
        long.paste(p.resize((sw, sh), Image.LANCZOS), (0, y))
        y += sh + gap
    long_path = os.path.join(outdir, f"{stem}_长图.png")
    long.save(long_path, "PNG")
    print("saved:", long_path, long.size)
    print(f"完成：{total} 页 + 1 张长图")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("用法: python render.py spec.json")
    main(sys.argv[1])
