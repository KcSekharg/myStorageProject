from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    server_url: str = "http://127.0.0.1:8000"
    heartbeat_interval_seconds: int = 60
    state_dir: Path = Path(".agent_state")
    telemetry_latency_interval_seconds: int = 900
    telemetry_throughput_interval_seconds: int = 21600
    telemetry_geo_interval_seconds: int = 86400
    http_max_connections: int = 10
    http_keepalive_connections: int = 5


settings = AgentSettings()
settings.state_dir.mkdir(parents=True, exist_ok=True)