import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from dotenv import load_dotenv

load_dotenv()


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None:
        return default
    return int(value.strip())


def env_list(name: str, default: str) -> List[str]:
    raw = os.getenv(name, default)
    return [item.strip().upper() for item in raw.split(",") if item.strip()]


@dataclass
class Settings:
    list_url: str = os.getenv("FUNDAMENTUS_LIST_URL", "https://www.fundamentus.com.br/resultado.php")
    details_url: str = os.getenv(
        "FUNDAMENTUS_DETAILS_URL",
        "https://www.fundamentus.com.br/detalhes.php?papel={ticker}",
    )

    collect_details: bool = env_bool("FUNDAMENTUS_COLLECT_DETAILS", True)
    detail_tickers: List[str] = field(
        default_factory=lambda: env_list("FUNDAMENTUS_DETAIL_TICKERS", "PETR4,VALE3")
    )

    headless: bool = env_bool("BOTCITY_HEADLESS", True)
    page_load_strategy: str = os.getenv("BOTCITY_PAGE_LOAD_STRATEGY", "eager")
    timeout_ms: int = env_int("BOTCITY_TIMEOUT_MS", 20000)
    wait_after_open_ms: int = env_int("BOTCITY_WAIT_AFTER_OPEN_MS", 3000)
    window_width: int = env_int("BOTCITY_WINDOW_WIDTH", 1440)
    window_height: int = env_int("BOTCITY_WINDOW_HEIGHT", 2200)

    output_dir: Path = Path(os.getenv("OUTPUT_DIR", "output"))
    chrome_bin: str = os.getenv("CHROME_BIN", "/usr/bin/chromium")
    chromedriver_bin: str = os.getenv("CHROMEDRIVER_BIN", "/usr/bin/chromedriver")
    user_agent: str = os.getenv(
        "HTTP_USER_AGENT",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    )

    def ensure_dirs(self) -> None:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "raw").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "screenshots").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "details").mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()