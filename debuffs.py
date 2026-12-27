from __future__ import annotations

from dataclasses import dataclass
from weather_data import WeatherSnapshot


@dataclass
class Debuff:
    id: str
    title: str
    detail: str
    severity: str  # "critical" | "warning" | "caution"
    icon_key: str
    priority: int  # lower number = higher priority


RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
STORM_CODES = {95, 96, 99}


def evaluate_debuffs(snapshot: WeatherSnapshot) -> list[Debuff]:
    debuffs: list[Debuff] = []
    seen_ids: set[str] = set()

    def add(d: Debuff) -> None:
        if d.id not in seen_ids:
            seen_ids.add(d.id)
            debuffs.append(d)

    # 1. NWS Severe Weather Alerts
    for alert in snapshot.alerts:
        ev_lower = alert.event.lower()
        end_suffix = f" · {alert.ends_label}" if alert.ends_label else ""
        if "tornado" in ev_lower:
            is_warn = "warning" in ev_lower
            add(
                Debuff(
                    id="tornado",
                    title="TORNADO WARN" if is_warn else "TORNADO WATCH",
                    detail=f"Take shelter{end_suffix}" if is_warn else f"Stay alert{end_suffix}",
                    severity="critical",
                    icon_key="tornado",
                    priority=1,
                )
            )
        elif any(k in ev_lower for k in ("hurricane", "tropical storm")):
            add(
                Debuff(
                    id="hurricane",
                    title=alert.event.upper()[:16],
                    detail=f"NWS Alert{end_suffix}",
                    severity="critical",
                    icon_key="tornado",
                    priority=2,
                )
            )
        elif "severe thunderstorm" in ev_lower:
            add(
                Debuff(
                    id="storm",
                    title="SEVERE STORM",
                    detail=f"NWS Alert{end_suffix}",
                    severity="critical",
                    icon_key="storm",
                    priority=3,
                )
            )
        elif "flood" in ev_lower:
            add(
                Debuff(
                    id="flood",
                    title="FLOOD ALERT",
                    detail=f"{alert.event}{end_suffix}"[:28],
                    severity="warning",
                    icon_key="rain",
                    priority=4,
                )
            )
        elif "heat" in ev_lower:
            add(
                Debuff(
                    id="heat",
                    title="HEAT WARNING",
                    detail=f"Feels {snapshot.feels_like_f:.0f}°F{end_suffix}",
                    severity="warning",
                    icon_key="heat",
                    priority=5,
                )
            )
        elif "freeze" in ev_lower or "frost" in ev_lower:
            add(
                Debuff(
                    id="freeze",
                    title="FREEZE ALERT",
                    detail=f"Low {snapshot.low_f:.0f}°F{end_suffix}",
                    severity="warning",
                    icon_key="freeze",
                    priority=6,
                )
            )
        elif "air quality" in ev_lower:
            add(
                Debuff(
                    id="aqi",
                    title="AIR QUALITY ALERT",
                    detail=f"US AQI {snapshot.us_aqi} ({snapshot.aqi_category})",
                    severity="warning",
                    icon_key="mask",
                    priority=7,
                )
            )

    # 2. Air Quality thresholds
    if snapshot.us_aqi >= 151:
        add(
            Debuff(
                id="aqi",
                title="UNHEALTHY AIR",
                detail=f"AQI {snapshot.us_aqi} · PM2.5 {snapshot.pm25:.0f}",
                severity="critical",
                icon_key="mask",
                priority=4,
            )
        )
    elif snapshot.us_aqi >= 101:
        add(
            Debuff(
                id="aqi",
                title="POOR AIR QUALITY",
                detail=f"AQI {snapshot.us_aqi} · Sensitive groups",
                severity="warning",
                icon_key="mask",
                priority=7,
            )
        )
    elif snapshot.us_aqi >= 75:
        add(
            Debuff(
                id="aqi",
                title="HAZY AIR",
                detail=f"Moderate AQI {snapshot.us_aqi}",
                severity="caution",
                icon_key="mask",
                priority=12,
            )
        )

    # 3. Heat threshold (even without NWS advisory)
    if snapshot.feels_like_f >= 100.0:
        add(
            Debuff(
                id="heat",
                title="EXTREME HEAT",
                detail=f"Feels like {snapshot.feels_like_f:.0f}°F",
                severity="warning",
                icon_key="heat",
                priority=6,
            )
        )

    # 4. Freeze threshold
    if snapshot.temp_f <= 34.0:
        add(
            Debuff(
                id="freeze",
                title="CHILLY / FREEZE",
                detail=f"Currently {snapshot.temp_f:.0f}°F",
                severity="warning",
                icon_key="freeze",
                priority=8,
            )
        )

    # 5. Rain / Thunderstorm detection
    max_pop = max((h.precip_prob for h in snapshot.hourly[:3]), default=0)
    peak_hour = next((h.time_label for h in snapshot.hourly[:3] if h.precip_prob == max_pop), "")
    if snapshot.weather_code in STORM_CODES:
        add(
            Debuff(
                id="rain",
                title="THUNDERSTORM",
                detail=f"Active storm · {max_pop}% rain",
                severity="warning",
                icon_key="storm",
                priority=8,
            )
        )
    elif snapshot.weather_code in RAIN_CODES:
        add(
            Debuff(
                id="rain",
                title="RAINING NOW",
                detail=f"Bring umbrella · {max_pop}% next",
                severity="caution",
                icon_key="rain",
                priority=9,
            )
        )
    elif max_pop >= 40:
        add(
            Debuff(
                id="rain",
                title="RAIN LIKELY",
                detail=f"{max_pop}% chance around {peak_hour}",
                severity="caution",
                icon_key="rain",
                priority=10,
            )
        )

    # 6. High Wind
    if snapshot.wind_gusts_mph >= 30.0:
        add(
            Debuff(
                id="wind",
                title="GUSTY WINDS",
                detail=f"Gusts up to {snapshot.wind_gusts_mph:.0f} mph",
                severity="caution",
                icon_key="wind",
                priority=11,
            )
        )

    # 7. High UV
    if snapshot.uv_index >= 8.0:
        add(
            Debuff(
                id="uv",
                title="HIGH UV INDEX",
                detail=f"UV {snapshot.uv_index:.1f} · Wear sunscreen",
                severity="caution",
                icon_key="uv",
                priority=13,
            )
        )

    debuffs.sort(key=lambda d: d.priority)
    return debuffs


def pick_cat_mood(debuffs: list[Debuff]) -> tuple[str, str]:
    """Return (mood_key, short_caption) based on highest-priority active debuff."""
    if not debuffs:
        return "chill", "Purrfect Jax weather!"

    top = debuffs[0]
    mapping = {
        "tornado": ("tornado", "Batten down the hatches!"),
        "hurricane": ("tornado", "Stay safe indoors!"),
        "storm": ("rain", "Thunder! Hide under bed!"),
        "aqi": ("mask", "Air's rough — mask up!"),
        "heat": ("heat", "Too hot to loaf outside!"),
        "freeze": ("freeze", "Brr! Blanket mode on."),
        "rain": ("rain", "Don't forget an umbrella!"),
        "flood": ("rain", "Watch out for puddles!"),
        "wind": ("wind", "Hold onto your whiskers!"),
        "uv": ("heat", "Shady nap recommended!"),
    }
    return mapping.get(top.id, ("chill", "Watching the skies..."))
