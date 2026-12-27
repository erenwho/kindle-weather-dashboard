from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps


def _supersampled(size: int, bg: int = 255) -> tuple[Image.Image, ImageDraw.ImageDraw, int]:
    scale = 2
    s = size * scale
    img = Image.new("L", (s, s), bg)
    return img, ImageDraw.Draw(img), s


def _finalize(img: Image.Image, size: int) -> Image.Image:
    return img.resize((size, size), Image.Resampling.LANCZOS)


def draw_weather_icon(size: int, icon_key: str, bg: int = 255, fg: int = 15) -> Image.Image:
    img, d, s = _supersampled(size, bg)
    lw = max(3, s // 22)
    mid_gray = 190 if bg > 128 else 85

    def draw_sun(cx: float, cy: float, r: float, ray_len: float) -> None:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=fg, width=lw)
        for i in range(8):
            ang = i * math.pi / 4
            x1 = cx + math.cos(ang) * (r + ray_len * 0.45)
            y1 = cy + math.sin(ang) * (r + ray_len * 0.45)
            x2 = cx + math.cos(ang) * (r + ray_len * 1.35)
            y2 = cy + math.sin(ang) * (r + ray_len * 1.35)
            d.line([x1, y1, x2, y2], fill=fg, width=lw)

    def draw_cloud(cx: float, cy: float, w: float, h: float, fill: int = bg) -> None:
        # Compose cloud from overlapping circles + bottom rect, then outline cleanly
        r1 = h * 0.42
        r2 = h * 0.56
        r3 = h * 0.38
        left_x = cx - w * 0.27
        mid_x = cx - w * 0.02
        right_x = cx + w * 0.26
        base_y = cy + h * 0.34

        # Outer black silhouette
        for (px, py, r) in [
            (left_x, base_y - r1, r1),
            (mid_x, base_y - r2 * 1.05, r2),
            (right_x, base_y - r3, r3),
        ]:
            d.ellipse([px - r - lw, py - r - lw, px + r + lw, py + r + lw], fill=fg)
        d.rectangle([left_x, base_y - r1, right_x, base_y + lw], fill=fg)

        # Inner fill
        for (px, py, r) in [
            (left_x, base_y - r1, r1),
            (mid_x, base_y - r2 * 1.05, r2),
            (right_x, base_y - r3, r3),
        ]:
            d.ellipse([px - r, py - r, px + r, py + r], fill=fill)
        d.rectangle([left_x, base_y - r1, right_x, base_y], fill=fill)

    if icon_key == "sun":
        draw_sun(s * 0.5, s * 0.5, s * 0.20, s * 0.14)
    elif icon_key == "partly_cloudy":
        draw_sun(s * 0.35, s * 0.36, s * 0.14, s * 0.10)
        draw_cloud(s * 0.55, s * 0.56, s * 0.62, s * 0.42, fill=bg)
    elif icon_key == "cloud":
        draw_cloud(s * 0.50, s * 0.50, s * 0.72, s * 0.48, fill=mid_gray)
    elif icon_key == "rain":
        draw_cloud(s * 0.50, s * 0.38, s * 0.68, s * 0.42, fill=mid_gray)
        for rx in (0.34, 0.50, 0.66):
            x = s * rx
            y = s * 0.65
            d.line([x, y, x - s * 0.06, y + s * 0.17], fill=fg, width=lw)
    elif icon_key == "storm":
        draw_cloud(s * 0.50, s * 0.35, s * 0.68, s * 0.40, fill=mid_gray)
        bolt = [
            (s * 0.52, s * 0.52),
            (s * 0.40, s * 0.71),
            (s * 0.50, s * 0.71),
            (s * 0.43, s * 0.90),
            (s * 0.63, s * 0.66),
            (s * 0.52, s * 0.66),
        ]
        d.polygon(bolt, fill=fg)
    elif icon_key == "fog":
        draw_cloud(s * 0.50, s * 0.38, s * 0.66, s * 0.40, fill=bg)
        for i, fy in enumerate((0.64, 0.74, 0.84)):
            pad = 0.22 + (i % 2) * 0.06
            d.line([s * pad, s * fy, s * (1.0 - pad), s * fy], fill=fg, width=lw)
    elif icon_key == "snow":
        draw_cloud(s * 0.50, s * 0.38, s * 0.68, s * 0.42, fill=bg)
        for rx in (0.34, 0.50, 0.66):
            cx, cy = s * rx, s * 0.74
            r = s * 0.055
            for k in range(3):
                ang = k * math.pi / 3
                d.line(
                    [cx - math.cos(ang) * r, cy - math.sin(ang) * r, cx + math.cos(ang) * r, cy + math.sin(ang) * r],
                    fill=fg,
                    width=max(2, lw - 1),
                )
    else:
        draw_cloud(s * 0.50, s * 0.50, s * 0.70, s * 0.46, fill=bg)

    return _finalize(img, size)


def draw_debuff_icon(size: int, icon_key: str, inverted: bool = False) -> Image.Image:
    bg = 20 if inverted else 255
    fg = 250 if inverted else 15
    img, d, s = _supersampled(size, bg)
    lw = max(3, s // 14)

    if icon_key == "tornado":
        # Stacked tapering spiral rings
        widths = [0.68, 0.54, 0.40, 0.26, 0.14]
        offsets = [0.0, 0.04, -0.03, 0.03, -0.02]
        for idx, (w, off) in enumerate(zip(widths, offsets)):
            y = s * (0.20 + idx * 0.15)
            cx = s * (0.50 + off)
            hw = s * w * 0.5
            hh = s * 0.055
            d.arc([cx - hw, y - hh, cx + hw, y + hh], start=0, end=340, fill=fg, width=lw)
    elif icon_key == "heat":
        # Stylized bold flame / thermometer sun
        cx, cy = s * 0.50, s * 0.56
        outer = [
            (cx, s * 0.14),
            (cx + s * 0.24, s * 0.46),
            (cx + s * 0.26, s * 0.68),
            (cx + s * 0.12, s * 0.84),
            (cx - s * 0.12, s * 0.84),
            (cx - s * 0.26, s * 0.68),
            (cx - s * 0.24, s * 0.46),
        ]
        d.polygon(outer, fill=fg)
        inner = [
            (cx, s * 0.42),
            (cx + s * 0.11, s * 0.62),
            (cx + s * 0.06, s * 0.76),
            (cx - s * 0.06, s * 0.76),
            (cx - s * 0.11, s * 0.62),
        ]
        d.polygon(inner, fill=bg)
    elif icon_key == "mask":
        # Surgical/N95 mask icon
        box = [s * 0.24, s * 0.30, s * 0.76, s * 0.74]
        d.rounded_rectangle(box, radius=s * 0.10, fill=bg, outline=fg, width=lw)
        # Pleats
        for py in (0.45, 0.58):
            d.line([s * 0.33, s * py, s * 0.67, s * py], fill=fg, width=max(2, lw - 1))
        # Ear loops
        d.arc([s * 0.10, s * 0.35, s * 0.32, s * 0.69], start=90, end=270, fill=fg, width=lw)
        d.arc([s * 0.68, s * 0.35, s * 0.90, s * 0.69], start=270, end=90, fill=fg, width=lw)
    elif icon_key == "rain":
        # Bold raindrop
        cx = s * 0.50
        d.polygon([(cx, s * 0.15), (s * 0.26, s * 0.58), (s * 0.74, s * 0.58)], fill=fg)
        d.ellipse([s * 0.26, s * 0.38, s * 0.74, s * 0.86], fill=fg)
        # Inner highlight arc
        d.arc([s * 0.35, s * 0.48, s * 0.55, s * 0.76], start=110, end=220, fill=bg, width=max(2, lw - 1))
    elif icon_key == "storm":
        bolt = [
            (s * 0.56, s * 0.12),
            (s * 0.24, s * 0.54),
            (s * 0.48, s * 0.54),
            (s * 0.40, s * 0.88),
            (s * 0.76, s * 0.44),
            (s * 0.52, s * 0.44),
        ]
        d.polygon(bolt, fill=fg)
    elif icon_key == "wind":
        for idx, (y_frac, end_x) in enumerate([(0.32, 0.78), (0.52, 0.86), (0.72, 0.68)]):
            y = s * y_frac
            d.line([s * 0.16, y, s * end_x, y], fill=fg, width=lw)
            r = s * 0.08
            if idx != 2:
                d.arc([s * end_x - r, y - 2 * r, s * end_x + r, y], start=180, end=90, fill=fg, width=lw)
            else:
                d.arc([s * end_x - r, y, s * end_x + r, y + 2 * r], start=270, end=180, fill=fg, width=lw)
    elif icon_key == "uv":
        cx, cy = s * 0.50, s * 0.50
        r = s * 0.18
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fg)
        for i in range(8):
            ang = i * math.pi / 4
            d.line(
                [
                    cx + math.cos(ang) * (r + s * 0.07),
                    cy + math.sin(ang) * (r + s * 0.07),
                    cx + math.cos(ang) * (r + s * 0.19),
                    cy + math.sin(ang) * (r + s * 0.19),
                ],
                fill=fg,
                width=lw,
            )
    elif icon_key == "freeze":
        cx, cy = s * 0.50, s * 0.50
        r = s * 0.34
        for i in range(3):
            ang = i * math.pi / 3
            d.line(
                [cx - math.cos(ang) * r, cy - math.sin(ang) * r, cx + math.cos(ang) * r, cy + math.sin(ang) * r],
                fill=fg,
                width=lw,
            )
        d.ellipse([cx - s * 0.07, cy - s * 0.07, cx + s * 0.07, cy + s * 0.07], fill=fg)
    else:
        # Sparkle / buff star
        cx, cy = s * 0.50, s * 0.50
        pts = [
            (cx, s * 0.14),
            (cx + s * 0.10, cy - s * 0.10),
            (s * 0.86, cy),
            (cx + s * 0.10, cy + s * 0.10),
            (cx, s * 0.86),
            (cx - s * 0.10, cy + s * 0.10),
            (s * 0.14, cy),
            (cx - s * 0.10, cy - s * 0.10),
        ]
        d.polygon(pts, fill=fg)

    return _finalize(img, size)


def draw_cat_avatar(size: int, mood: str = "chill", assets_dir: Path | None = None) -> Image.Image:
    """
    Draws the iconic chunky black pixel-art loaf cat (pointed ears with crisp white
    inner-ear highlights, sleepy horizontal white eyes, stubby curled tail on right)
    with reactive weather moods.
    If assets/cat_<mood>.png exists, loads and fits that image instead.
    """
    if assets_dir is not None:
        for candidate in (assets_dir / f"cat_{mood}.png", assets_dir / "cat_default.png"):
            if candidate.exists():
                custom = Image.open(candidate).convert("L")
                custom = ImageOps.contain(custom, (size, size), Image.Resampling.LANCZOS)
                canvas = Image.new("L", (size, size), 255)
                ox = (size - custom.width) // 2
                oy = (size - custom.height) // 2
                canvas.paste(custom, (ox, oy))
                return canvas

    # 34x30 crisp pixel-art grid (gives room above the loaf for umbrella / heat / tornado)
    gw, gh = 34, 30
    # Palette codes:
    #  '.' = white background
    #  '#' = solid black cat ink
    #  'D' = checkerboard dither (umbrella canopy / smog)
    #  'W' = pure white (inner ears, eyes, mask, sweat drop)
    grid = [["." for _ in range(gw)] for _ in range(gh)]

    def px(x: int, y: int, c: str) -> None:
        if 0 <= x < gw and 0 <= y < gh:
            grid[y][x] = c

    def rect(x1: int, y1: int, x2: int, y2: int, c: str) -> None:
        for yy in range(y1, y2 + 1):
            for xx in range(x1, x2 + 1):
                px(xx, yy, c)

    def line_px(x1: int, y1: int, x2: int, y2: int, c: str) -> None:
        dx = abs(x2 - x1)
        dy = abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx - dy
        x, y = x1, y1
        while True:
            px(x, y, c)
            if x == x2 and y == y2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    # Base loaf cat sprite (26w x 15h), faithful to the uploaded pixel loaf cat
    ox = 4
    oy = 12 if mood in ("rain", "heat", "tornado") else 10

    loaf_rows = [
        "..#.......#...............",  # 0  ear tips
        ".###.....###..............",  # 1
        ".#W##...##W##.............",  # 2  white inner ears
        ".#WW##.##WW##.............",  # 3
        ".#W######WW###............",  # 4
        ".################.........",  # 5  head/back slope
        ".#################........",  # 6
        ".##################.......",  # 7
        ".##################.......",  # 8
        "##################..#####.",  # 9  sleek 2px tail starts curving out
        "##########################",  # 10 tail joins loaf smoothly
        "####################..####",  # 11 eyes row + tail tip dips slightly
        "###################.......",  # 12 loaf lower body
        ".################.........",  # 13
        "..#############...........",  # 14 loaf base
    ]

    for r_idx, row in enumerate(loaf_rows):
        for c_idx, ch in enumerate(row):
            if ch in ("#", "W"):
                px(ox + c_idx, oy + r_idx, ch)

    # Eyes on the loaf face (left eye cols 2..4, right eye cols 9..11, row 11)
    ey = oy + 11
    if mood == "tornado":
        # Suddenly WIDE AWAKE startled O O eyes!
        rect(ox + 2, ey - 2, ox + 4, ey, "W")
        px(ox + 3, ey - 1, "#")
        rect(ox + 9, ey - 2, ox + 11, ey, "W")
        px(ox + 10, ey - 1, "#")
    elif mood == "mask":
        # Sleepy eyes shifted slightly up + white face mask over lower front
        rect(ox + 2, ey - 2, ox + 4, ey - 2, "W")
        rect(ox + 9, ey - 2, ox + 11, ey - 2, "W")
        rect(ox + 3, ey, ox + 10, ey + 2, "W")
        px(ox + 2, ey + 1, "W")
        px(ox + 11, ey + 1, "W")
        for x in range(ox + 4, ox + 10):
            px(x, ey + 1, "D")
    elif mood == "wind":
        # Squinting > < eyes
        px(ox + 2, ey - 1, "W")
        px(ox + 3, ey, "W")
        px(ox + 2, ey + 1, "W")
        px(ox + 11, ey - 1, "W")
        px(ox + 10, ey, "W")
        px(ox + 11, ey + 1, "W")
    else:
        # Iconic sleepy horizontal white eyes (- -) from the reference!
        rect(ox + 2, ey, ox + 4, ey, "W")
        rect(ox + 9, ey, ox + 11, ey, "W")

    # Mood accessories & environmental flair
    if mood == "chill":
        # Cozy little pixel "z Z" floating above the sleepy loaf!
        # Small 'z'
        rect(ox + 16, oy + 2, ox + 18, oy + 2, "#")
        px(ox + 17, oy + 3, "#")
        rect(ox + 16, oy + 4, ox + 18, oy + 4, "#")
        # Larger 'Z'
        rect(ox + 20, oy - 3, ox + 23, oy - 3, "#")
        px(ox + 22, oy - 2, "#")
        px(ox + 21, oy - 1, "#")
        rect(ox + 20, oy, ox + 23, oy, "#")
    elif mood == "rain":
        # Crisp pixel umbrella hovering over the loaf + raindrops
        uy = 6
        for x in range(4, 24):
            px(x, uy + 2, "#")
        for x in range(6, 22):
            px(x, uy + 1, "D")
        for x in range(9, 19):
            px(x, uy, "D")
        for x in range(9, 19):
            px(x, uy - 1, "#")
        px(7, uy, "#")
        px(8, uy, "#")
        px(19, uy, "#")
        px(20, uy, "#")
        px(5, uy + 1, "#")
        px(22, uy + 1, "#")
        px(14, uy - 2, "#")
        # Umbrella handle tucked behind the right ear/back
        for y in range(uy + 3, oy + 6):
            px(19, y, "#")
        # Falling pixel raindrops
        for rx, ry in [(3, 12), (2, 20), (26, 8), (29, 14), (31, 9)]:
            px(rx, ry, "#")
            px(rx - 1, ry + 1, "#")
    elif mood == "heat":
        # Wavy pixel heat lines rising above the loaf + white sweat drop
        for hx in (8, 14, 20):
            px(hx, 4, "#")
            px(hx + 1, 5, "#")
            px(hx, 6, "#")
            px(hx + 1, 7, "#")
        px(ox + 14, oy + 8, "W")
        px(ox + 14, oy + 9, "W")
        px(ox + 13, oy + 9, "W")
    elif mood == "mask":
        # Little dithered smog puffs floating above
        rect(5, 4, 9, 6, "D")
        rect(22, 5, 27, 7, "D")
    elif mood == "tornado":
        # Pixel wind streaks on left + mini pixel tornado funnel top-right
        line_px(2, 5, 9, 5, "#")
        line_px(4, 8, 10, 8, "#")
        line_px(21, 3, 29, 3, "#")
        line_px(22, 5, 28, 5, "#")
        line_px(23, 7, 27, 7, "#")
        px(25, 9, "#")
    elif mood == "freeze":
        # Tiny cozy striped scarf stripe along the loaf's neck + shiver marks
        rect(ox + 1, oy + 12, ox + 13, oy + 13, "W")
        for x in range(ox + 2, ox + 13, 2):
            px(x, oy + 12, "#")
        px(ox - 1, oy + 7, "#")
        px(ox - 2, oy + 8, "#")
        px(ox - 1, oy + 9, "#")

    # Convert 34x30 grid to crisp grayscale image
    pixel_img = Image.new("L", (gw, gh), 255)
    pix = pixel_img.load()
    for y in range(gh):
        for x in range(gw):
            code = grid[y][x]
            if code == "#":
                pix[x, y] = 15
            elif code == "D":
                pix[x, y] = 15 if (x + y) % 2 == 0 else 255
            else:
                pix[x, y] = 255

    # Crisp integer nearest-neighbor upscale centered inside size x size
    scale = max(1, min(size // gw, size // gh))
    scaled = pixel_img.resize((gw * scale, gh * scale), Image.Resampling.NEAREST)
    canvas = Image.new("L", (size, size), 255)
    ox_c = (size - scaled.width) // 2
    oy_c = (size - scaled.height) // 2
    canvas.paste(scaled, (ox_c, oy_c))
    return canvas
