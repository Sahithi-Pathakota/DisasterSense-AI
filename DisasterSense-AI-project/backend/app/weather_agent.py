"""Open-Meteo forecast lookup and clearly labelled rainfall baseline."""

import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen


SAMPLE_WEATHER = {
    "location_name": "Hyderabad (sample)",
    "latitude": 17.385,
    "longitude": 78.487,
    "temperature_c": 29.0,
    "humidity_percent": 68,
    "current_rain_mm": 0.0,
    "wind_speed_kmh": 12.0,
    "rainfall_mm_24h": 72.0,
    "rainfall_class": "Heavy",
    "risk_category": "Moderate",
    "period_start": "Sample period",
    "period_hours": 24,
    "source": "Built-in illustrative sample data (not live weather)",
    "source_url": None,
}


IMD_RAINFALL_CLASSES = (
    (2.5, "Very light"),
    (15.6, "Light"),
    (64.5, "Moderate"),
    (115.6, "Heavy"),
    (204.5, "Very heavy"),
    (float("inf"), "Extremely heavy"),
)


def classify_rainfall_24h(rainfall_mm: float) -> dict:
    """Map a 24-hour forecast total to IMD rainfall bands and prototype risk.

    The IMD bands describe observed daily station rainfall. Applying them to a
    model forecast is an educational indicator, not an official forecast warning.
    """
    if rainfall_mm < 0:
        raise ValueError("rainfall_mm must be non-negative")
    rainfall_class = next(label for upper, label in IMD_RAINFALL_CLASSES if rainfall_mm < upper)
    if rainfall_mm >= 115.6:
        risk = "High"
    elif rainfall_mm >= 64.5:
        risk = "Moderate"
    else:
        risk = "Low"
    return {
        "rainfall_mm_24h": round(rainfall_mm, 1),
        "rainfall_class": rainfall_class,
        "risk_category": risk,
        "risk_method": "Prototype mapping from 24-hour forecast rainfall; not an official warning",
    }


def fetch_rainfall_forecast_24h(latitude: float, longitude: float) -> dict:
    query = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "hourly": "precipitation",
        "forecast_hours": 24,
        "timezone": "auto",
    })
    url = f"https://api.open-meteo.com/v1/forecast?{query}"
    request = Request(url, headers={"User-Agent": "DisasterSenseAI-StudentPrototype/1.0"})
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))

    hours = payload.get("hourly", {}).get("time", [])
    values = payload.get("hourly", {}).get("precipitation", [])
    total = sum(float(value) for value in values if value is not None)
    result = classify_rainfall_24h(total)
    result.update({
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "period_start": hours[0] if hours else None,
        "period_hours": len(hours),
        "source": "Open-Meteo forecast API",
        "source_url": "https://open-meteo.com/en/docs",
    })
    return result


def fetch_weather_assessment(latitude: float, longitude: float) -> dict:
    """Fetch current readings and the next 24 hours of rain for a dashboard card."""
    query = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "hourly": "precipitation",
        "forecast_hours": 24,
        "timezone": "auto",
    })
    request = Request(
        f"https://api.open-meteo.com/v1/forecast?{query}",
        headers={"User-Agent": "DisasterSenseAI-StudentPrototype/1.0"},
    )
    with urlopen(request, timeout=12) as response:
        payload = json.loads(response.read().decode("utf-8"))

    current = payload.get("current", {})
    hourly = payload.get("hourly", {})
    rainfall = sum(float(value) for value in hourly.get("precipitation", []) if value is not None)
    assessment = classify_rainfall_24h(rainfall)
    assessment.update({
        "latitude": payload.get("latitude", latitude),
        "longitude": payload.get("longitude", longitude),
        "temperature_c": current.get("temperature_2m"),
        "humidity_percent": current.get("relative_humidity_2m"),
        "current_rain_mm": current.get("precipitation"),
        "wind_speed_kmh": current.get("wind_speed_10m"),
        "period_start": (hourly.get("time") or [None])[0],
        "period_hours": len(hourly.get("time", [])),
        "source": "Open-Meteo forecast API",
        "source_url": "https://open-meteo.com/en/docs",
    })
    return assessment
