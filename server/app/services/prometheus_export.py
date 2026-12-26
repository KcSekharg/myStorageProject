from app.services.metrics import leadership_metrics, unit_economics


def render_metrics(db) -> str:
    m = leadership_metrics(db)
    econ = unit_economics(db)
    lines = [
        "# HELP crowdstorage_active_agents Active host agents",
        "# TYPE crowdstorage_active_agents gauge",
        f"crowdstorage_active_agents {m['supply']['active_agents']}",
        "# HELP crowdstorage_fill_rate Allocated vs utilized storage ratio",
        "# TYPE crowdstorage_fill_rate gauge",
        f"crowdstorage_fill_rate {m['supply']['fill_rate']}",
        "# HELP crowdstorage_proof_pass_rate Historical proof success ratio",
        "# TYPE crowdstorage_proof_pass_rate gauge",
        f"crowdstorage_proof_pass_rate {m['supply']['proof_pass_rate']}",
        "# HELP crowdstorage_rebuild_queue_depth Pending rebuild tasks",
        "# TYPE crowdstorage_rebuild_queue_depth gauge",
        f"crowdstorage_rebuild_queue_depth {m['platform']['rebuild_queue_depth']}",
        "# HELP crowdstorage_rebuild_oldest_hours Age of oldest pending rebuild task",
        "# TYPE crowdstorage_rebuild_oldest_hours gauge",
        f"crowdstorage_rebuild_oldest_hours {m['platform']['rebuild_oldest_hours']}",
        "# HELP crowdstorage_rebuild_median_hours Median time to complete rebuild",
        "# TYPE crowdstorage_rebuild_median_hours gauge",
        f"crowdstorage_rebuild_median_hours {econ['rebuild_median_hours']}",
        "# HELP crowdstorage_relay_gb_month Relay bytes metered this month",
        "# TYPE crowdstorage_relay_gb_month gauge",
        f"crowdstorage_relay_gb_month {econ['relay_gb_month']}",
    ]
    return "\n".join(lines) + "\n"