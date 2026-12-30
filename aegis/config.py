import os
from typing import Optional
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load .env file if available
load_dotenv()


class Settings(BaseModel):
    # System
    app_name: str = "AEGIS Multi-Agent Trading System"
    app_version: str = "1.0.0"
    environment: str = os.getenv("AEGIS_ENV", "development")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./aegis.db")
    redis_url: Optional[str] = os.getenv("REDIS_URL", None)

    # Risk Governor Parameters
    initial_equity: float = float(os.getenv("INITIAL_EQUITY", "100000.0"))
    max_daily_drawdown_pct: float = float(os.getenv("MAX_DAILY_DRAWDOWN_PCT", "2.5"))
    max_total_drawdown_pct: float = float(os.getenv("MAX_TOTAL_DRAWDOWN_PCT", "8.0"))
    base_risk_per_trade_pct: float = float(os.getenv("BASE_RISK_PER_TRADE_PCT", "0.5"))
    min_risk_per_trade_pct: float = float(os.getenv("MIN_RISK_PER_TRADE_PCT", "0.25"))
    max_risk_per_trade_pct: float = float(os.getenv("MAX_RISK_PER_TRADE_PCT", "1.0"))
    max_spread_ratio: float = float(os.getenv("MAX_SPREAD_RATIO", "1.5"))
    consensus_threshold: float = float(os.getenv("CONSENSUS_THRESHOLD", "0.65"))

    # Survival Engine Parameters
    initial_agent_health: float = float(os.getenv("INITIAL_AGENT_HEALTH", "100.0"))
    idle_decay_per_cycle: float = float(os.getenv("IDLE_DECAY_PER_CYCLE", "0.05"))
    active_weight_min: float = 0.5
    active_weight_max: float = 2.0
    probation_weight: float = 0.25
    archived_weight: float = 0.0
    probation_lookback: int = 30
    shadow_probation_requirement: int = 50

    # Integration API Keys
    alpha_vantage_api_key: Optional[str] = os.getenv("ALPHA_VANTAGE_API_KEY", None)

    # LLM Configuration
    default_llm_provider: str = os.getenv("DEFAULT_LLM_PROVIDER", "mock")
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY", None)
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    anthropic_api_key: Optional[str] = os.getenv("ANTHROPIC_API_KEY", None)
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.1")
    deepseek_api_key: Optional[str] = os.getenv("DEEPSEEK_API_KEY", None)
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    agent_timeout_seconds: float = float(os.getenv("AGENT_TIMEOUT_SECONDS", "4.0"))

    # Execution Bridge
    default_broker: str = os.getenv("DEFAULT_BROKER", "paper")
    mt5_account: Optional[int] = int(os.getenv("MT5_ACCOUNT", "0")) if os.getenv("MT5_ACCOUNT") else None
    mt5_password: Optional[str] = os.getenv("MT5_PASSWORD", None)
    mt5_server: Optional[str] = os.getenv("MT5_SERVER", None)
    mt5_path: Optional[str] = os.getenv("MT5_PATH", None)

    # Paper Feed Simulation
    paper_feed_fast_mode: bool = os.getenv("PAPER_FEED_FAST_MODE", "False").lower() in ("true", "1", "yes")
    paper_feed_cycle_interval_seconds: int = int(os.getenv("PAPER_FEED_CYCLE_INTERVAL_SECONDS", "60"))


    # Server
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
