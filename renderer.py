from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from art import draw_cat_avatar, draw_debuff_icon, draw_weather_icon
from debuffs import Debuff, evaluate_debuffs, pick_cat_mood
from weather_data import WeatherSnapshot


FONT_CANDIDATES_BOLD = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_CANDIDATES_REGULAR = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
FONT_CANDIDATES_MONO = [
    "C:/Windows/Fonts/consolab.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]


def _load_font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = FONT_CANDIDATES_MONO if mono else (FONT_CANDIDATES_BOLD if bold else FONT_CANDIDATES_REGULAR)
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])


def _truncate_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> str:
    w, _ = _text_size(draw, text, font)
    if w <= max_w:
        return text
    trimmed = text
    while len(trimmed) > 3:
        trimmed = trimmed[:-1]
        w, _ = _text_size(draw, trimmed + "…", font)
        if w <= max_w:
            return trimmed + "…"
    return trimmed


def render_dashboard(
    snapshot: WeatherSnapshot,
    width: int = 1072,
    height: int = 758,
    assets_dir: Path | None = None,
) -> Image.Image:
    """
    Renders the complete grayscale e-ink weather dashboard at the target resolution.
    Base layout is designed for 1072x758 (landscape Kindle aspect ratio) and scales cleanly
    if another resolution is requested.
    """
    base_w, base_h = 1072, 758
    img = Image.new("L", (base_w, base_h), 255)
    d = ImageDraw.Draw(img)

    debuffs = evaluate_debuffs(snapshot)
    cat_mood, cat_caption = pick_cat_mood(debuffs)

    # Palette (8-bit grayscale optimized for crisp e-ink contrast)
    BLACK = 15
    DARK = 65
    MID = 135
    LIGHT = 215
    PALE = 240
    WHITE = 255

    # Fonts
    f_city = _load_font(28, bold=True)
    f_meta = _load_font(17, bold=False)
    f_badge = _load_font(15, bold=True)
    f_temp_big = _load_font(112, bold=True)
    f_cond = _load_font(30, bold=True)
    f_sub = _load_font(19, bold=False)
    f_section = _load_font(16, bold=True)
    f_aqi_num = _load_font(44, bold=True)
    f_card_title = _load_font(18, bold=True)
    f_card_small = _load_font(15, bold=False)
    f_debuff_title = _load_font(16, bold=True)
    f_debuff_sub = _load_font(14, bold=False)
    f_caption = _load_font(17, bold=True)

    pad = 24
    header_h = 62

    # ── TOP HEADER BAR ───────────────────────────────────────────────────────
    d.line([pad, header_h, base_w - pad, header_h], fill=BLACK, width=3)
    d.text((pad, 16), snapshot.location, font=f_city, fill=BLACK)

    date_str = snapshot.fetched_at.strftime("%a, %b %d · %I:%M %p").replace(" 0", " ")
    refresh_tag = "30m SYNC"
    rw, rh = _text_size(d, refresh_tag, f_badge)
    tag_x2 = base_w - pad
    tag_x1 = tag_x2 - rw - 22
    d.rounded_rectangle([tag_x1, 18, tag_x2, 46], radius=6, fill=BLACK)
    d.text(((tag_x1 + tag_x2) // 2, 32), refresh_tag, font=f_badge, fill=WHITE, anchor="mm")

    dw, _ = _text_size(d, date_str, f_meta)
    d.text((tag_x1 - dw - 16, 32), date_str, font=f_meta, fill=DARK, anchor="lm")

    # Optional critical alert banner across top if there's an extreme NWS alert
    content_top = header_h + 16
    critical_alerts = [db for db in debuffs if db.severity == "critical"]
    if critical_alerts:
        banner_h = 40
        d.rounded_rectangle([pad, content_top, base_w - pad, content_top + banner_h], radius=8, fill=BLACK)
        top_alert = critical_alerts[0]
        banner_text = f"ALERT: {top_alert.title} — {top_alert.detail}"
        if len(critical_alerts) > 1:
            banner_text += f"  (+{len(critical_alerts) - 1} more)"
        banner_text = _truncate_text(d, banner_text, f_card_title, base_w - 2 * pad - 32)
        d.text((pad + 16, content_top + 9), banner_text, font=f_card_title, fill=WHITE)
        content_top += banner_h + 14

    # ── TWO-COLUMN LAYOUT ────────────────────────────────────────────────────
    # Left column: weather + AQI + forecast; Right column: Cat Avatar + Debuffs
    col_gap = 20
    left_w = 656
    left_x1 = pad
    left_x2 = left_x1 + left_w
    right_x1 = left_x2 + col_gap
    right_x2 = base_w - pad
    right_w = right_x2 - right_x1
    bottom_y = base_h - pad

    # ── LEFT COLUMN: HERO WEATHER CARD ───────────────────────────────────────
    hero_h = 206 if not critical_alerts else 188
    hero_y1 = content_top
    hero_y2 = hero_y1 + hero_h
    d.rounded_rectangle([left_x1, hero_y1, left_x2, hero_y2], radius=14, fill=WHITE, outline=BLACK, width=2)

    # Weather icon
    w_icon_size = 128 if not critical_alerts else 116
    w_icon = draw_weather_icon(w_icon_size, snapshot.icon_key)
    img.paste(w_icon, (left_x1 + 22, hero_y1 + (hero_h - w_icon_size) // 2))

    # Big Temperature
    temp_str = f"{snapshot.temp_f:.0f}°"
    temp_x = left_x1 + 22 + w_icon_size + 14
    temp_y = hero_y1 + (18 if not critical_alerts else 10)
    d.text((temp_x, temp_y), temp_str, font=f_temp_big, fill=BLACK)

    # Condition + Stats to the right of temp
    tw, _ = _text_size(d, temp_str, f_temp_big)
    info_x = temp_x + tw + 18
    info_max_w = left_x2 - info_x - 16

    cond_str = _truncate_text(d, snapshot.condition_text, f_cond, info_max_w)
    d.text((info_x, hero_y1 + 24), cond_str, font=f_cond, fill=BLACK)

    stats_lines = [
        f"Feels like {snapshot.feels_like_f:.0f}°F",
        f"H {snapshot.high_f:.0f}°  /  L {snapshot.low_f:.0f}°",
        f"Humidity {snapshot.humidity_pct}%  ·  UV {snapshot.uv_index:.1f}",
        f"Wind {snapshot.wind_mph:.0f} mph (gust {snapshot.wind_gusts_mph:.0f})",
    ]
    sy = hero_y1 + 66
    line_step = 28 if not critical_alerts else 25
    for line in stats_lines:
        d.text((info_x, sy), _truncate_text(d, line, f_sub, info_max_w), font=f_sub, fill=DARK)
        sy += line_step

    # ── LEFT COLUMN: AIR QUALITY (AQI) CARD ──────────────────────────────────
    aqi_y1 = hero_y2 + 14
    aqi_h = 120 if not critical_alerts else 112
    aqi_y2 = aqi_y1 + aqi_h
    d.rounded_rectangle([left_x1, aqi_y1, left_x2, aqi_y2], radius=14, fill=PALE, outline=BLACK, width=2)

    d.text((left_x1 + 20, aqi_y1 + 12), "AIR QUALITY (US AQI)", font=f_section, fill=DARK)

    # Big AQI Number + Category Pill
    aqi_num_str = str(snapshot.us_aqi)
    d.text((left_x1 + 20, aqi_y1 + 38), aqi_num_str, font=f_aqi_num, fill=BLACK)
    anw, _ = _text_size(d, aqi_num_str, f_aqi_num)

    pill_text = snapshot.aqi_category.upper()
    pw, ph = _text_size(d, pill_text, f_badge)
    pill_x1 = left_x1 + 20 + anw + 14
    pill_y1 = aqi_y1 + 50
    pill_x2 = pill_x1 + pw + 22
    pill_y2 = pill_y1 + max(28, ph + 14)
    pill_fill = BLACK if snapshot.us_aqi >= 101 else WHITE
    pill_fg = WHITE if snapshot.us_aqi >= 101 else BLACK
    d.rounded_rectangle([pill_x1, pill_y1, pill_x2, pill_y2], radius=6, fill=pill_fill, outline=BLACK, width=2)
    d.text(((pill_x1 + pill_x2) // 2, (pill_y1 + pill_y2) // 2), pill_text, font=f_badge, fill=pill_fg, anchor="mm")

    # Segmented AQI bar on right side of AQI card
    bar_x1 = left_x1 + 280
    bar_x2 = left_x2 - 22
    bar_y1 = aqi_y1 + 44
    bar_h = 18
    seg_count = 5  # Good, Mod, USG, Unhealthy, Very Unhealthy+
    seg_gap = 5
    seg_w = (bar_x2 - bar_x1 - seg_gap * (seg_count - 1)) / seg_count
    seg_shades = [WHITE, LIGHT, MID, DARK, BLACK]
    for i in range(seg_count):
        sx1 = bar_x1 + i * (seg_w + seg_gap)
        sx2 = sx1 + seg_w
        d.rounded_rectangle([sx1, bar_y1, sx2, bar_y1 + bar_h], radius=4, fill=seg_shades[i], outline=BLACK, width=1)

    # Pointer triangle showing current AQI on 0..250 scale
    norm = max(0.0, min(1.0, snapshot.us_aqi / 250.0))
    px = bar_x1 + norm * (bar_x2 - bar_x1)
    d.polygon([(px, bar_y1 - 2), (px - 7, bar_y1 - 12), (px + 7, bar_y1 - 12)], fill=BLACK)

    # PM2.5 and Ozone details under bar
    pollutant_str = f"PM2.5: {snapshot.pm25:.1f} µg/m³   ·   Ozone: {snapshot.ozone:.0f} µg/m³"
    d.text((bar_x1, bar_y1 + 28), pollutant_str, font=f_card_small, fill=DARK)

    # ── LEFT COLUMN: HOURLY + 4-DAY FORECAST CARD ────────────────────────────
    fc_y1 = aqi_y2 + 14
    fc_y2 = bottom_y
    d.rounded_rectangle([left_x1, fc_y1, left_x2, fc_y2], radius=14, fill=WHITE, outline=BLACK, width=2)

    # Split into Hourly (top) and Daily (bottom)
    mid_fc_y = fc_y1 + int((fc_y2 - fc_y1) * 0.54)
    d.line([left_x1 + 18, mid_fc_y, left_x2 - 18, mid_fc_y], fill=LIGHT, width=2)

    d.text((left_x1 + 20, fc_y1 + 10), "UPCOMING HOURS", font=f_section, fill=DARK)
    if snapshot.hourly:
        slot_w = (left_w - 40) // len(snapshot.hourly)
        h_compact = bool(critical_alerts)
        h_ic_sz = 42 if h_compact else 48
        for idx, hp in enumerate(snapshot.hourly):
            sx = left_x1 + 20 + idx * slot_w
            cx = sx + slot_w // 2

            d.text((cx, fc_y1 + (38 if h_compact else 44)), hp.time_label, font=f_card_title, fill=BLACK, anchor="mm")

            h_icon = draw_weather_icon(h_ic_sz, hp.icon_key)
            ic_y = fc_y1 + (52 if h_compact else 58)
            img.paste(h_icon, (cx - h_ic_sz // 2, ic_y))

            d.text((cx, ic_y + h_ic_sz + 12), f"{hp.temp_f:.0f}°", font=f_card_title, fill=BLACK, anchor="mm")
            d.text((cx, ic_y + h_ic_sz + 32), f"{hp.precip_prob}% rain", font=f_card_small, fill=DARK, anchor="mm")

    # 4-Day Outlook row
    d.text((left_x1 + 20, mid_fc_y + 10), "4-DAY OUTLOOK", font=f_section, fill=DARK)
    if snapshot.daily:
        slot_w = (left_w - 40) // len(snapshot.daily)
        d_compact = bool(critical_alerts)
        d_ic_sz = 36 if d_compact else 40
        for idx, dp in enumerate(snapshot.daily):
            sx = left_x1 + 20 + idx * slot_w
            cx = sx + slot_w // 2

            d.text((cx, mid_fc_y + (36 if d_compact else 42)), dp.day_label, font=f_card_title, fill=BLACK, anchor="mm")

            d_icon = draw_weather_icon(d_ic_sz, dp.icon_key)
            ic_y = mid_fc_y + (48 if d_compact else 54)
            img.paste(d_icon, (cx - d_ic_sz // 2, ic_y))

            d.text((cx, ic_y + d_ic_sz + 13), f"{dp.high_f:.0f}° / {dp.low_f:.0f}°", font=f_card_small, fill=BLACK, anchor="mm")

    # ── RIGHT COLUMN: CAT AVATAR + RPG DEBUFF PANEL ──────────────────────────
    panel_y1 = content_top
    panel_y2 = bottom_y
    d.rounded_rectangle([right_x1, panel_y1, right_x2, panel_y2], radius=14, fill=WHITE, outline=BLACK, width=2)

    # Cat avatar centered at top of right column
    cat_size = 216 if not critical_alerts else 196
    cat_img = draw_cat_avatar(cat_size, mood=cat_mood, assets_dir=assets_dir)
    cat_x = right_x1 + (right_w - cat_size) // 2
    cat_y = panel_y1 + 14
    img.paste(cat_img, (cat_x, cat_y))

    # Speech/caption pill under cat
    cap_y = cat_y + cat_size + 4
    cap_h = 34
    cap_text = _truncate_text(d, f"“{cat_caption}”", f_caption, right_w - 28)
    d.rounded_rectangle(
        [right_x1 + 14, cap_y, right_x2 - 14, cap_y + cap_h],
        radius=8,
        fill=PALE,
        outline=MID,
        width=1,
    )
    d.text(((right_x1 + right_x2) // 2, cap_y + cap_h // 2), cap_text, font=f_caption, fill=BLACK, anchor="mm")

    # Divider before Debuffs section
    debuff_top = cap_y + cap_h + 12
    d.line([right_x1 + 16, debuff_top, right_x2 - 16, debuff_top], fill=BLACK, width=2)

    sec_label = f"ACTIVE DEBUFFS ({len(debuffs)})" if debuffs else "STATUS EFFECTS"
    d.text((right_x1 + 18, debuff_top + 10), sec_label, font=f_section, fill=BLACK)

    list_y = debuff_top + 36
    footer_reserve = 26 if len(debuffs) > 4 else 14
    avail_h = panel_y2 - list_y - footer_reserve

    if not debuffs:
        # Cozy Buff Card!
        card_h = 74
        d.rounded_rectangle([right_x1 + 16, list_y, right_x2 - 16, list_y + card_h], radius=10, fill=PALE, outline=BLACK, width=2)
        b_icon = draw_debuff_icon(44, "buff", inverted=False)
        b_icon = b_icon.point(lambda p: PALE if p > 240 else p)
        img.paste(b_icon, (right_x1 + 28, list_y + 15))
        d.text((right_x1 + 84, list_y + 15), "ALL CLEAR", font=f_debuff_title, fill=BLACK)
        d.text((right_x1 + 84, list_y + 39), "No weather debuffs active", font=f_debuff_sub, fill=DARK)
    else:
        # Render up to 4 debuff badges cleanly
        max_cards = 4
        shown = debuffs[:max_cards]
        gap = 10
        card_h = min(64, (avail_h - gap * (len(shown) - 1)) // max(1, len(shown)))
        for db in shown:
            is_crit = db.severity == "critical"
            is_warn = db.severity == "warning"
            bg_c = BLACK if is_crit else (PALE if is_warn else WHITE)
            fg_c = WHITE if is_crit else BLACK
            sub_c = LIGHT if is_crit else DARK
            border_w = 2 if (is_crit or is_warn) else 1

            d.rounded_rectangle(
                [right_x1 + 16, list_y, right_x2 - 16, list_y + card_h],
                radius=10,
                fill=bg_c,
                outline=BLACK,
                width=border_w,
            )

            ic_size = min(38, card_h - 16)
            ic_img = draw_debuff_icon(ic_size, db.icon_key, inverted=is_crit)
            # Match icon background to card background when card is PALE
            if bg_c == PALE:
                ic_img = ic_img.point(lambda p: PALE if p > 240 else p)
            img.paste(ic_img, (right_x1 + 26, list_y + (card_h - ic_size) // 2))

            text_x = right_x1 + 26 + ic_size + 12
            text_max_w = right_x2 - 24 - text_x
            title_t = _truncate_text(d, db.title, f_debuff_title, text_max_w)
            detail_t = _truncate_text(d, db.detail, f_debuff_sub, text_max_w)

            d.text((text_x, list_y + max(6, card_h // 2 - 20)), title_t, font=f_debuff_title, fill=fg_c)
            d.text((text_x, list_y + max(26, card_h // 2 + 2)), detail_t, font=f_debuff_sub, fill=sub_c)
            list_y += card_h + gap

        if len(debuffs) > max_cards:
            more_str = f"+ {len(debuffs) - max_cards} more debuffs"
            mw, _ = _text_size(d, more_str, f_debuff_sub)
            d.text((right_x1 + (right_w - mw) // 2, panel_y2 - 22), more_str, font=f_debuff_sub, fill=DARK)

    if (width, height) != (base_w, base_h):
        img = img.resize((width, height), Image.Resampling.LANCZOS)

    return img
