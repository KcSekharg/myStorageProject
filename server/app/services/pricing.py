from app.config import settings

REGION_MULTIPLIERS: dict[str, float] = {
    "us-east": 1.0,
    "us-west": 1.05,
    "eu-west": 1.1,
    "eu-central": 1.1,
    "ap-south": 1.2,
    "ap-southeast": 1.15,
    "unknown": 0.9,
}

CUSTOMER_TIERS: dict[str, dict[str, float]] = {
    "edge_standard": {"storage_per_gb_month": 0.018, "egress_per_gb": 0.08, "relay_markup": 0.02},
    "edge_infrequent": {"storage_per_gb_month": 0.010, "egress_per_gb": 0.10, "relay_markup": 0.02},
    "edge_archive": {"storage_per_gb_month": 0.004, "egress_per_gb": 0.12, "relay_markup": 0.03},
}

ACCRUAL_CENTS_PER_SCORE_HOUR = 0.05


def bandwidth_factor(download_mbps: float | None, upload_mbps: float | None) -> float:
    if download_mbps is None and upload_mbps is None:
        return 0.5
    down = download_mbps or 0.0
    up = upload_mbps or 0.0
    effective = min(down, up)
    return max(0.2, min(1.0, effective / 50.0))


def uptime_factor(qualified: bool, rolling_uptime_ratio: float) -> float:
    if not qualified:
        return 0.0
    return max(0.5, min(1.0, rolling_uptime_ratio))


def region_factor(region: str | None) -> float:
    if not region:
        return REGION_MULTIPLIERS["unknown"]
    return REGION_MULTIPLIERS.get(region.lower(), 1.0)


def mobile_fairness_factor(
    *,
    platform: str | None,
    on_wifi: bool | None,
    battery_charging: bool | None,
) -> float:
    if not platform or "android" not in platform.lower() and "ios" not in platform.lower():
        return 1.0
    factor = 0.75
    if on_wifi:
        factor += 0.15
    if battery_charging:
        factor += 0.10
    return min(1.0, factor)


def contribution_score(
    *,
    allocated_gb: float,
    qualified: bool,
    rolling_uptime_ratio: float,
    download_mbps: float | None,
    upload_mbps: float | None,
    region: str | None,
    reliability_factor: float = 1.0,
    trust_multiplier: float = 1.0,
    mobile_fairness: float = 1.0,
) -> float:
    if allocated_gb <= 0:
        return 0.0
    return (
        allocated_gb
        * uptime_factor(qualified, rolling_uptime_ratio)
        * bandwidth_factor(download_mbps, upload_mbps)
        * region_factor(region)
        * reliability_factor
        * trust_multiplier
        * mobile_fairness
    )


def accrual_cents_for_tick(score: float, interval_seconds: int) -> int:
    hours = interval_seconds / 3600.0
    raw = score * ACCRUAL_CENTS_PER_SCORE_HOUR * hours
    return int(max(0, round(raw)))


def customer_storage_charge(logical_gb_avg: float, tier: str) -> float:
    rates = CUSTOMER_TIERS.get(tier, CUSTOMER_TIERS["edge_standard"])
    return logical_gb_avg * rates["storage_per_gb_month"]


def platform_split(gross_cents: int) -> tuple[int, int]:
    fee = int(round(gross_cents * settings.platform_fee_rate))
    pool = gross_cents - fee
    return fee, pool