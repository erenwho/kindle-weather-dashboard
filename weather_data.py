from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo
import requests

JAX_LAT = 30.3322
JAX_LON = -81.6557
JAX_TZ = ZoneInfo("America/New_York")
USER_AGENT = "KindleWeatherDashboard/0.1 (Jacksonville personal e-ink dashboard)"


WMO_DESCRIPTIONS: dict[int, tuple[str, str]] = {
    0: ("Clear Sky", "sun"),
    1: ("Mainly Clear", "sun"),
    2: ("Partly Cloudy", "partly_cloudy"),
    3: ("Overcast", "cloud"),
    45: ("Foggy", "fog"),
    48: ("Rime Fog", "fog"),
    51: ("Light Drizzle", "rain"),
    53: ("Drizzle", "rain"),
    55: ("Heavy Drizzle", "rain"),
    56: ("Freezing Drizzle", "rain"),
    57: ("Freezing Drizzle", "rain"),
    61: ("Light Rain", "rain"),
    63: ("Rain", "rain"),
    65: ("Heavy Rain", "rain"),
    66: ("Freezing Rain", "rain"),
    67: ("Freezing Rain", "rain"),
    71: ("Light Snow", "snow"),
    73: ("Snow", "snow"),
    75: ("Heavy Snow", "snow"),
    77: ("Snow Grains", "snow"),
    80: ("Rain Showers", "rain"),
    81: ("Rain Showers", "rain"),
    82: ("Heavy Showers", "rain"),
    85: ("Snow Showers", "snow"),
    86: ("Heavy Snow", "snow"),
    95: ("Thunderstorm", "storm"),
    96: ("T-Storm + Hail", "storm"),
    99: ("Severe T-Storm", "storm"),
}


@dataclass
class HourlyPoint:
    time_label: str
    temp_f: float
    precip_prob: int
    weather_code: int
    icon_key: str


@dataclass
class DailyPoint:
    day_label: str
    high_f: float
    low_f: float
    precip_prob: int
    weather_code: int
    icon_key: str


@dataclass
class WeatherAlert:
    event: str
    severity: str
    headline: str
    ends_label: str = ""


@dataclass
class WeatherSnapshot:
    location: str
    fetched_at: datetime
    temp_f: float
    feels_like_f: float
    high_f: float
    low_f: float
    humidity_pct: int
    wind_mph: float
    wind_gusts_mph: float
    uv_index: float
    weather_code: int
    condition_text: str
    icon_key: str
    us_aqi: int
    aqi_category: str
    pm25: float
    ozone: float
    hourly: list[HourlyPoint] = field(default_factory=list)
    daily: list[DailyPoint] = field(default_factory=list)
    alerts: list[WeatherAlert] = field(default_factory=list)


def wmo_info(code: int) -> tuple[str, str]:
    return WMO_DESCRIPTIONS.get(code, ("Unknown", "cloud"))


def aqi_category_label(us_aqi: int) -> str:
    if us_aqi <= 50:
        return "Good"
    if us_aqi <= 100:
        return "Moderate"
    if us_aqi <= 150:
        return "Sensitive"
    if us_aqi <= 200:
        return "Unhealthy"
    if us_aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def _format_hour_label(iso_str: str) -> str:
    dt = datetime.fromisoformat(iso_str)
    hour = dt.hour % 12 or 12
    suffix = "AM" if dt.hour < 12 else "PM"
    return f"{hour} {suffix}"


def _format_day_label(iso_date: str, index: int) -> str:
    if index == 0:
        return "Today"
    dt = datetime.fromisoformat(iso_date)
    return dt.strftime("%a")


def fetch_nws_alerts(lat: float = JAX_LAT, lon: float = JAX_LON) -> list[WeatherAlert]:
    url = f"https://api.weather.gov/alerts/active?point={lat:.4f},{lon:.4f}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/geo+json"}
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return []

    alerts: list[WeatherAlert] = []
    seen_events: set[str] = set()
    for feat in data.get("features", []):
        props = feat.get("properties", {})
        event = (props.get("event") or "").strip()
        if not event or event in seen_events:
            continue
        seen_events.add(event)
        severity = (props.get("severity") or "Unknown").strip()
        headline = (props.get("headline") or event).strip()
        ends_raw = props.get("ends") or props.get("expires") or ""
        ends_label = ""
        if ends_raw:
            try:
                end_dt = datetime.fromisoformat(ends_raw).astimezone(JAX_TZ)
                ends_label = f"Until {end_dt.strftime('%I:%M %p').lstrip('0')}"
            except ValueError:
                ends_label = ""
        alerts.append(
            WeatherAlert(
                event=event,
                severity=severity,
                headline=headline,
                ends_label=ends_label,
            )
        )
    return alerts


def fetch_jacksonville_weather(
    lat: float = JAX_LAT,
    lon: float = JAX_LON,
    location_name: str = "JACKSONVILLE, FL",
) -> WeatherSnapshot:
    now = datetime.now(JAX_TZ)

    forecast_url = "https://api.open-meteo.com/v1/forecast"
    forecast_params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "apparent_temperature",
                "weather_code",
                "wind_speed_10m",
                "wind_gusts_10m",
            ]
        ),
        "hourly": "temperature_2m,precipitation_probability,weather_code,uv_index",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "timezone": "America/New_York",
        "forecast_days": 4,
    }
    f_resp = requests.get(forecast_url, params=forecast_params, timeout=12)
    f_resp.raise_for_status()
    f_data = f_resp.json()

    aqi_url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    aqi_params = {
        "latitude": lat,
        "longitude": lon,
        "current": "us_aqi,pm2_5,ozone,uv_index",
        "timezone": "America/New_York",
    }
    a_resp = requests.get(aqi_url, params=aqi_params, timeout=12)
    a_resp.raise_for_status()
    a_data = a_resp.json()

    alerts = fetch_nws_alerts(lat, lon)

    cur = f_data["current"]
    cur_code = int(cur.get("weather_code", 0))
    cond_text, icon_key = wmo_info(cur_code)

    hourly_raw = f_data["hourly"]
    h_times: list[str] = hourly_raw["time"]
    h_temps: list[float] = hourly_raw["temperature_2m"]
    h_pops: list[int] = hourly_raw["precipitation_probability"]
    h_codes: list[int] = hourly_raw["weather_code"]
    h_uvs: list[float] = hourly_raw.get("uv_index", [0.0] * len(h_times))

    # Find first hourly slot at or after current local hour
    now_iso_prefix = now.strftime("%Y-%m-%dT%H:00")
    start_idx = 0
    for idx, t in enumerate(h_times):
        if t >= now_iso_prefix:
            start_idx = idx
            break

    current_uv = float(h_uvs[start_idx]) if start_idx < len(h_uvs) and h_uvs[start_idx] is not None else 0.0

    # Pick 4 upcoming slots spaced every 3 hours (+1h, +4h, +7h, +10h)
    hourly_points: list[HourlyPoint] = []
    for offset in (1, 4, 7, 10):
        idx = start_idx + offset
        if idx < len(h_times):
            code = int(h_codes[idx])
            _, h_icon = wmo_info(code)
            hourly_points.append(
                HourlyPoint(
                    time_label=_format_hour_label(h_times[idx]),
                    temp_f=float(h_temps[idx]),
                    precip_prob=int(h_pops[idx] or 0),
                    weather_code=code,
                    icon_key=h_icon,
                )
            )

    daily_raw = f_data["daily"]
    d_times: list[str] = daily_raw["time"]
    d_max: list[float] = daily_raw["temperature_2m_max"]
    d_min: list[float] = daily_raw["temperature_2m_min"]
    d_pop: list[int] = daily_raw["precipitation_probability_max"]
    d_codes: list[int] = daily_raw["weather_code"]

    daily_points: list[DailyPoint] = []
    for i in range(min(4, len(d_times))):
        code = int(d_codes[i])
        _, d_icon = wmo_info(code)
        daily_points.append(
            DailyPoint(
                day_label=_format_day_label(d_times[i], i),
                high_f=float(d_max[i]),
                low_f=float(d_min[i]),
                precip_prob=int(d_pop[i] or 0),
                weather_code=code,
                icon_key=d_icon,
            )
        )

    aqi_cur = a_data.get("current", {})
    us_aqi = int(round(float(aqi_cur.get("us_aqi") or 0)))
    pm25 = float(aqi_cur.get("pm2_5") or 0.0)
    ozone = float(aqi_cur.get("ozone") or 0.0)
    if aqi_cur.get("uv_index") is not None:
        current_uv = max(current_uv, float(aqi_cur["uv_index"]))

    return WeatherSnapshot(
        location=location_name,
        fetched_at=now,
        temp_f=float(cur["temperature_2m"]),
        feels_like_f=float(cur["apparent_temperature"]),
        high_f=float(d_max[0]) if d_max else float(cur["temperature_2m"]),
        low_f=float(d_min[0]) if d_min else float(cur["temperature_2m"]),
        humidity_pct=int(round(float(cur["relative_humidity_2m"]))),
        wind_mph=float(cur["wind_speed_10m"]),
        wind_gusts_mph=float(cur.get("wind_gusts_10m") or cur["wind_speed_10m"]),
        uv_index=current_uv,
        weather_code=cur_code,
        condition_text=cond_text,
        icon_key=icon_key,
        us_aqi=us_aqi,
        aqi_category=aqi_category_label(us_aqi),
        pm25=pm25,
        ozone=ozone,
        hourly=hourly_points,
        daily=daily_points,
        alerts=alerts,
    )


def make_demo_snapshot(scenario: str = "debuffs") -> WeatherSnapshot:
    """Create realistic Jacksonville demo snapshots to preview cat moods and debuffs."""
    now = datetime.now(JAX_TZ)

    if scenario == "chill":
        return WeatherSnapshot(
            location="JACKSONVILLE, FL",
            fetched_at=now,
            temp_f=73.0,
            feels_like_f=73.0,
            high_f=78.0,
            low_f=61.0,
            humidity_pct=52,
            wind_mph=7.0,
            wind_gusts_mph=11.0,
            uv_index=5.2,
            weather_code=1,
            condition_text="Mainly Clear",
            icon_key="sun",
            us_aqi=28,
            aqi_category="Good",
            pm25=5.4,
            ozone=48.0,
            hourly=[
                HourlyPoint("1 PM", 75, 5, 1, "sun"),
                HourlyPoint("4 PM", 78, 10, 2, "partly_cloudy"),
                HourlyPoint("7 PM", 71, 5, 1, "sun"),
                HourlyPoint("10 PM", 65, 0, 0, "sun"),
            ],
            daily=[
                DailyPoint("Today", 78, 61, 10, 1, "sun"),
                DailyPoint("Mon", 80, 62, 15, 2, "partly_cloudy"),
                DailyPoint("Tue", 77, 60, 20, 2, "partly_cloudy"),
                DailyPoint("Wed", 75, 58, 10, 0, "sun"),
            ],
            alerts=[],
        )

    if scenario == "rain":
        return WeatherSnapshot(
            location="JACKSONVILLE, FL",
            fetched_at=now,
            temp_f=76.0,
            feels_like_f=79.0,
            high_f=81.0,
            low_f=69.0,
            humidity_pct=86,
            wind_mph=14.0,
            wind_gusts_mph=22.0,
            uv_index=3.1,
            weather_code=63,
            condition_text="Rain Showers",
            icon_key="rain",
            us_aqi=34,
            aqi_category="Good",
            pm25=6.8,
            ozone=41.0,
            hourly=[
                HourlyPoint("1 PM", 76, 80, 63, "rain"),
                HourlyPoint("4 PM", 78, 65, 80, "rain"),
                HourlyPoint("7 PM", 74, 40, 51, "rain"),
                HourlyPoint("10 PM", 71, 20, 3, "cloud"),
            ],
            daily=[
                DailyPoint("Today", 81, 69, 80, 63, "rain"),
                DailyPoint("Mon", 84, 70, 50, 80, "rain"),
                DailyPoint("Tue", 86, 71, 20, 2, "partly_cloudy"),
                DailyPoint("Wed", 85, 70, 15, 1, "sun"),
            ],
            alerts=[],
        )

    if scenario == "heat":
        return WeatherSnapshot(
            location="JACKSONVILLE, FL",
            fetched_at=now,
            temp_f=96.0,
            feels_like_f=107.0,
            high_f=98.0,
            low_f=78.0,
            humidity_pct=74,
            wind_mph=9.0,
            wind_gusts_mph=14.0,
            uv_index=10.4,
            weather_code=2,
            condition_text="Hot & Humid",
            icon_key="partly_cloudy",
            us_aqi=112,
            aqi_category="Sensitive",
            pm25=39.5,
            ozone=118.0,
            hourly=[
                HourlyPoint("1 PM", 96, 15, 2, "partly_cloudy"),
                HourlyPoint("4 PM", 98, 35, 2, "partly_cloudy"),
                HourlyPoint("7 PM", 89, 25, 2, "partly_cloudy"),
                HourlyPoint("10 PM", 82, 10, 1, "sun"),
            ],
            daily=[
                DailyPoint("Today", 98, 78, 35, 2, "partly_cloudy"),
                DailyPoint("Mon", 97, 77, 45, 95, "storm"),
                DailyPoint("Tue", 94, 76, 50, 80, "rain"),
                DailyPoint("Wed", 92, 75, 30, 2, "partly_cloudy"),
            ],
            alerts=[
                WeatherAlert(
                    event="Heat Advisory",
                    severity="Moderate",
                    headline="Heat Advisory issued for Duval County",
                    ends_label="Until 7:00 PM",
                )
            ],
        )

    # Default "debuffs" / "tornado": showcases multiple stacked RPG debuffs
    return WeatherSnapshot(
        location="JACKSONVILLE, FL",
        fetched_at=now,
        temp_f=91.0,
        feels_like_f=103.0,
        high_f=94.0,
        low_f=75.0,
        humidity_pct=84,
        wind_mph=22.0,
        wind_gusts_mph=38.0,
        uv_index=8.5,
        weather_code=95,
        condition_text="Thunderstorm",
        icon_key="storm",
        us_aqi=138,
        aqi_category="Sensitive",
        pm25=51.2,
        ozone=124.0,
        hourly=[
            HourlyPoint("1 PM", 91, 85, 95, "storm"),
            HourlyPoint("4 PM", 87, 75, 65, "rain"),
            HourlyPoint("7 PM", 81, 45, 80, "rain"),
            HourlyPoint("10 PM", 77, 20, 3, "cloud"),
        ],
        daily=[
            DailyPoint("Today", 94, 75, 85, 95, "storm"),
            DailyPoint("Mon", 89, 73, 55, 80, "rain"),
            DailyPoint("Tue", 86, 71, 25, 2, "partly_cloudy"),
            DailyPoint("Wed", 85, 70, 15, 1, "sun"),
        ],
        alerts=[
            WeatherAlert(
                event="Tornado Warning",
                severity="Extreme",
                headline="Tornado Warning for Duval County",
                ends_label="Until 4:30 PM",
            ),
            WeatherAlert(
                event="Heat Advisory",
                severity="Moderate",
                headline="Heat Advisory for Northeast Florida",
                ends_label="Until 6:00 PM",
            ),
        ],
    )
