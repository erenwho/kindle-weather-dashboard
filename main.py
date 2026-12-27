from __future__ import annotations

import argparse
from pathlib import Path

from debuffs import evaluate_debuffs, pick_cat_mood
from renderer import render_dashboard
from weather_data import fetch_jacksonville_weather, make_demo_snapshot

KINDLE_PRESETS: dict[str, tuple[int, int]] = {
    "default": (1072, 758),       # Balanced landscape preview / Paperwhite 1-2 aspect
    "basic": (800, 600),          # Older Kindle Basic (landscape)
    "paperwhite3": (1448, 1072),  # Kindle Paperwhite 3 (landscape)
    "paperwhite4": (1448, 1072),  # Kindle Paperwhite 4 / 10th Gen (landscape)
    "paperwhite5": (1648, 1236),  # Kindle Paperwhite 5 (landscape)
    "oasis": (1680, 1264),        # Kindle Oasis 2 / 3 (landscape)
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a Kindle e-ink weather + AQI + cat debuff dashboard for Jacksonville, FL."
    )
    parser.add_argument(
        "--demo",
        choices=["debuffs", "chill", "rain", "heat"],
        default=None,
        help="Use a simulated Jacksonville weather scenario instead of live APIs.",
    )
    parser.add_argument(
        "--preset",
        choices=list(KINDLE_PRESETS.keys()),
        default="default",
        help="Target Kindle screen resolution preset (landscape).",
    )
    parser.add_argument("--width", type=int, default=None, help="Custom output width in pixels.")
    parser.add_argument("--height", type=int, default=None, help="Custom output height in pixels.")
    parser.add_argument(
        "--rotate",
        type=int,
        choices=[0, 90, 180, 270],
        default=0,
        help="Clockwise rotation in degrees (use 90 or 270 for Kindle portrait framebuffer).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output PNG path (defaults to output/dashboard_live.png or output/dashboard_demo_<mode>.png).",
    )
    args = parser.parse_args()

    width, height = KINDLE_PRESETS[args.preset]
    if args.width:
        width = args.width
    if args.height:
        height = args.height

    project_root = Path(__file__).parent
    assets_dir = project_root / "assets"
    out_dir = project_root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.demo:
        snapshot = make_demo_snapshot(args.demo)
        out_path = args.out or (out_dir / f"dashboard_demo_{args.demo}.png")
    else:
        snapshot = fetch_jacksonville_weather()
        out_path = args.out or (out_dir / "dashboard_live.png")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    debuffs = evaluate_debuffs(snapshot)
    mood, caption = pick_cat_mood(debuffs)

    img = render_dashboard(snapshot, width=width, height=height, assets_dir=assets_dir)
    if args.rotate:
        # PIL.Image.rotate rotates counter-clockwise; negate for clockwise degrees
        img = img.rotate(-args.rotate, expand=True)
    img.save(out_path, format="PNG", optimize=True)

    print(f"Saved: {out_path} ({img.width}x{img.height}, grayscale, rotate={args.rotate}°)")
    print(
        f"Jacksonville: {snapshot.temp_f:.0f}°F ({snapshot.condition_text}) | "
        f"US AQI: {snapshot.us_aqi} ({snapshot.aqi_category}) | "
        f"Alerts: {len(snapshot.alerts)} | Cat mood: {mood} ('{caption}')"
    )
    if debuffs:
        print("Active debuffs:")
        for db in debuffs:
            print(f"  - [{db.severity.upper()}] {db.title}: {db.detail}")
    else:
        print("Active debuffs: None (All Clear!)")


if __name__ == "__main__":
    main()
