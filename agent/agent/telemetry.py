import platform
import subprocess
import time
from pathlib import Path

import psutil

from agent.config import settings
from agent.telemetry_cache import get_fresh, put


def device_fingerprint() -> str:
    return f"{platform.node()}-{platform.system()}-{platform.machine()}"


def platform_name() -> str:
    return f"{platform.system()} {platform.release()}"


def storage_stats(path: Path | None = None) -> tuple[float, float]:
    root = path or Path.home()
    usage = psutil.disk_usage(str(root))
    return usage.free / (1024**3), usage.total / (1024**3)


def battery_stats() -> tuple[float | None, bool | None]:
    batt = psutil.sensors_battery()
    if batt is None:
        return None, None
    return float(batt.percent), bool(batt.power_plugged)


def network_hints() -> tuple[str | None, bool | None]:
    system = platform.system().lower()
    if system == "windows":
        try:
            proc = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True,
                text=True,
                timeout=8,
            )
            text_out = proc.stdout.lower()
            if "state" in text_out and "connected" in text_out:
                return "wifi", True
        except (subprocess.TimeoutExpired, OSError):
            pass
        return "unknown", False
    for iface, stats in psutil.net_if_stats().items():
        if stats.isup and iface.lower().startswith(("wl", "wifi", "en0")):
            return "wifi", True
    return "ethernet", False


def _latency_ms(host: str = "1.1.1.1", count: int = 2) -> float | None:
    system = platform.system().lower()
    try:
        cmd = ["ping", "-n", str(count), host] if system == "windows" else ["ping", "-c", str(count), host]
        start = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=12)
        elapsed = (time.perf_counter() - start) * 1000
        if proc.returncode != 0:
            return None
        return round(elapsed / count, 2)
    except (subprocess.TimeoutExpired, OSError):
        return None


def _estimate_throughput_mbps(http_client, sample_url: str | None = None) -> tuple[float | None, float | None]:
    url = sample_url or "https://speed.cloudflare.com/__down?bytes=500000"
    try:
        start = time.perf_counter()
        with http_client.stream("GET", url, timeout=20.0) as response:
            total = 0
            for chunk in response.iter_bytes():
                total += len(chunk)
        seconds = max(time.perf_counter() - start, 0.001)
        download = (total * 8) / seconds / 1_000_000
        upload = download * 0.3
        return round(download, 2), round(upload, 2)
    except Exception:
        return None, None


def _geo_from_ip(http_client) -> tuple[str | None, str]:
    try:
        ip = http_client.get("https://api.ipify.org", timeout=5.0).text.strip()
    except Exception:
        return None, "unknown"
    try:
        data = http_client.get(f"https://ipapi.co/{ip}/json/", timeout=5.0).json()
        continent = data.get("continent_code") or ""
        country = data.get("country_code") or ""
        if country in ("US", "CA"):
            region = (
                "us-east"
                if data.get("longitude", 0) and float(data.get("longitude", 0)) > -100
                else "us-west"
            )
        elif continent == "EU":
            region = "eu-west"
        elif country == "IN":
            region = "ap-south"
        elif country in ("SG", "AU", "JP", "KR"):
            region = "ap-southeast"
        else:
            region = "unknown"
        return ip, region
    except (ValueError, TypeError, Exception):
        return ip, "unknown"


def collect_telemetry(permissions: dict[str, bool], http_client) -> dict:
    free_gb, total_gb = storage_stats()
    battery_percent, charging = battery_stats()
    network_type, on_wifi = network_hints()

    lat = None
    if permissions.get("network_metrics", True):
        lat = get_fresh("latency_ms", settings.telemetry_latency_interval_seconds)
        if lat is None:
            lat = _latency_ms()
            if lat is not None:
                put("latency_ms", lat)

    down = up = None
    if permissions.get("network_metrics", True):
        cached = get_fresh("throughput", settings.telemetry_throughput_interval_seconds)
        if cached:
            down, up = cached
        else:
            down, up = _estimate_throughput_mbps(http_client)
            if down is not None:
                put("throughput", [down, up])

    ip = None
    region = "unknown"
    if permissions.get("location_region", True):
        cached_geo = get_fresh("geo", settings.telemetry_geo_interval_seconds)
        if cached_geo:
            ip, region = cached_geo
        else:
            ip, region = _geo_from_ip(http_client)
            put("geo", [ip, region])

    return {
        "battery_percent": battery_percent,
        "battery_charging": charging,
        "storage_free_gb": round(free_gb, 2),
        "storage_total_gb": round(total_gb, 2),
        "latency_ms": lat,
        "download_mbps": down,
        "upload_mbps": up,
        "public_ip": ip,
        "region": region,
        "network_type": network_type,
        "on_wifi": on_wifi,
        "permissions": permissions,
    }