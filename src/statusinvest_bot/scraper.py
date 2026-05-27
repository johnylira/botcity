from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from bs4 import BeautifulSoup
from botcity.web import WebBot, Browser, By
from botcity.web.browsers.chrome import default_options

from .config import settings


IGNORED_TOKENS = {
    "*",
    "**",
    "help_outline",
    "arrow_downward",
    "arrow_upward",
    "arrow_forward",
    "expand_more",
    "calendar_view_week",
    "photo_size_select_small",
    "compare_arrows",
    "record_voice_over",
    "content_copy",
    "chevron_left",
    "chevron_right",
    "library_add",
    "local_fire_department",
    "monetization_on",
    "people_alt",
    "groups",
    "account_balance_wallet",
    "settings_backup_restore",
}


FIELD_LABELS: Dict[str, List[str]] = {
    "current_price": ["Valor atual"],
    "min_52_weeks": ["Min. 52 semanas"],
    "max_52_weeks": ["Máx. 52 semanas"],
    "dividend_yield": ["Dividend Yield", "D.Y"],
    "valuation_12m": ["Valorização (12m)"],
    "tag_along": ["Tag Along"],
    "liquidity_daily_avg": ["Liq. méd. diária Liquidez média diária", "Liq. méd. diária"],
    "pl": ["P/L"],
    "peg_ratio": ["PEG Ratio"],
    "pvp": ["P/VP"],
    "ev_ebitda": ["EV/EBITDA"],
    "ev_ebit": ["EV/EBIT"],
    "p_ebitda": ["P/EBITDA"],
    "p_ebit": ["P/EBIT"],
    "vpa": ["VPA"],
    "p_ativo": ["P/Ativo"],
    "lpa": ["LPA"],
    "psr": ["P/SR"],
    "current_ratio": ["Liq. corrente"],
    "gross_margin": ["M. Bruta"],
    "ebitda_margin": ["M. EBITDA"],
    "ebit_margin": ["M. EBIT"],
    "net_margin": ["M. Líquida"],
    "roe": ["ROE"],
    "roa": ["ROA"],
    "roic": ["ROIC"],
    "asset_turnover": ["Giro ativos"],
    "revenue_cagr_5y": ["CAGR Receitas 5 anos"],
    "profit_cagr_5y": ["CAGR Lucros 5 anos"],
    "net_worth": ["Patrimônio líquido"],
    "assets": ["Ativos"],
    "current_assets": ["Ativo circulante"],
    "gross_debt": ["Dívida bruta"],
    "cash": ["Disponibilidade"],
    "net_debt": ["Dívida líquida"],
    "market_value": ["Valor de mercado"],
    "enterprise_value": ["Valor de firma"],
    "free_float": ["Free Float"],
    "sector": ["Setor de Atuação"],
    "subsector": ["Subsetor de Atuação"],
    "segment": ["Segmento de Atuação"],
}


@dataclass
class StockSnapshot:
    ticker: str
    company_name: Optional[str]
    page_title: Optional[str]
    url: str
    collected_at_utc: str
    current_price: Optional[str] = None
    min_52_weeks: Optional[str] = None
    max_52_weeks: Optional[str] = None
    dividend_yield: Optional[str] = None
    valuation_12m: Optional[str] = None
    tag_along: Optional[str] = None
    liquidity_daily_avg: Optional[str] = None
    pl: Optional[str] = None
    peg_ratio: Optional[str] = None
    pvp: Optional[str] = None
    ev_ebitda: Optional[str] = None
    ev_ebit: Optional[str] = None
    p_ebitda: Optional[str] = None
    p_ebit: Optional[str] = None
    vpa: Optional[str] = None
    p_ativo: Optional[str] = None
    lpa: Optional[str] = None
    psr: Optional[str] = None
    current_ratio: Optional[str] = None
    gross_margin: Optional[str] = None
    ebitda_margin: Optional[str] = None
    ebit_margin: Optional[str] = None
    net_margin: Optional[str] = None
    roe: Optional[str] = None
    roa: Optional[str] = None
    roic: Optional[str] = None
    asset_turnover: Optional[str] = None
    revenue_cagr_5y: Optional[str] = None
    profit_cagr_5y: Optional[str] = None
    net_worth: Optional[str] = None
    assets: Optional[str] = None
    current_assets: Optional[str] = None
    gross_debt: Optional[str] = None
    cash: Optional[str] = None
    net_debt: Optional[str] = None
    market_value: Optional[str] = None
    enterprise_value: Optional[str] = None
    free_float: Optional[str] = None
    sector: Optional[str] = None
    subsector: Optional[str] = None
    segment: Optional[str] = None
    raw_html_file: Optional[str] = None
    screenshot_file: Optional[str] = None


class StatusInvestScraper:
    def __init__(self) -> None:
        self.settings = settings
        self.bot = self._build_bot()

    def _build_bot(self) -> WebBot:
        bot = WebBot()
        bot.browser = Browser.CHROME
        bot.headless = self.settings.headless
        bot.driver_path = self.settings.chromedriver_bin

        options = default_options(
            headless=self.settings.headless,
            download_folder_path=str(self.settings.output_dir),
            page_load_strategy=self.settings.page_load_strategy,
            binary_path=self.settings.chrome_bin,
        )
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--window-size=1440,2200")
        options.add_argument(f"--user-agent={self.settings.user_agent}")

        bot.options = options
        return bot

    def run(self) -> None:
        rows: List[dict] = []

        try:
            for ticker in self.settings.symbols:
                rows.append(asdict(self.scrape_ticker(ticker)))
        finally:
            self.bot.stop_browser()

        df = pd.DataFrame(rows)
        csv_path = self.settings.output_dir / "statusinvest_stocks.csv"
        json_path = self.settings.output_dir / "statusinvest_stocks.json"

        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        df.to_json(json_path, orient="records", force_ascii=False, indent=2)

        print(f"Arquivo CSV gerado em: {csv_path}")
        print(f"Arquivo JSON gerado em: {json_path}")

    def scrape_ticker(self, ticker: str) -> StockSnapshot:
        url = f"{self.settings.base_url.rstrip('/')}/{ticker.lower()}"

        self.bot.browse(url)
        self.bot.set_screen_resolution(self.settings.window_width, self.settings.window_height)
        self.bot.find_element("body", By.CSS_SELECTOR, waiting_time=self.settings.timeout_ms, ensure_visible=True)
        self.bot.wait(self.settings.wait_after_open_ms)
        self._dismiss_possible_popups()

        html = self.bot.driver.page_source
        raw_file = self.settings.output_dir / "raw" / f"{ticker.lower()}.html"
        raw_file.write_text(html, encoding="utf-8")

        screenshot_file = self.settings.output_dir / "screenshots" / f"{ticker.lower()}.png"
        self.bot.get_screenshot(str(screenshot_file))

        soup = BeautifulSoup(html, "lxml")
        lines = self._extract_lines(soup)
        page_title = soup.title.get_text(" ", strip=True) if soup.title else None

        snapshot = StockSnapshot(
            ticker=ticker.upper(),
            company_name=self._extract_company_name(page_title, ticker),
            page_title=page_title,
            url=url,
            collected_at_utc=datetime.now(timezone.utc).isoformat(),
            raw_html_file=str(raw_file),
            screenshot_file=str(screenshot_file),
        )

        for field_name, labels in FIELD_LABELS.items():
            value = self._find_first_value(lines, labels)
            setattr(snapshot, field_name, value)

        return snapshot

    def _dismiss_possible_popups(self) -> None:
        scripts = [
            """
            const regex = /aceitar|concordo|fechar|continuar|ok|entendi/i;
            document.querySelectorAll('button, a').forEach(el => {
              const txt = (el.innerText || el.textContent || '').trim();
              if (regex.test(txt)) { try { el.click(); } catch (e) {} }
            });
            """,
            """
            document.querySelectorAll('[role="dialog"], .modal, [class*="cookie"], [class*="lgpd"]').forEach(el => {
              const btn = [...el.querySelectorAll('button, a')].find(x => /aceitar|concordo|fechar|continuar|ok|entendi/i.test((x.innerText || '').trim()));
              if (btn) { try { btn.click(); } catch (e) {} }
            });
            """,
        ]
        for script in scripts:
            try:
                self.bot.execute_javascript(script)
            except Exception:
                pass

    def _extract_lines(self, soup: BeautifulSoup) -> List[str]:
        text = soup.get_text("\n", strip=True)
        lines = []
        for raw in text.splitlines():
            cleaned = self._normalize(raw)
            if cleaned:
                lines.append(cleaned)
        return lines

    def _find_first_value(self, lines: List[str], labels: List[str]) -> Optional[str]:
        for label in labels:
            value = self._value_after_label(lines, label)
            if value:
                return value
        return None

    def _value_after_label(self, lines: List[str], label: str, window: int = 8) -> Optional[str]:
        needle = self._normalize(label).lower()

        for idx, line in enumerate(lines):
            if line.lower() != needle:
                continue

            for candidate in lines[idx + 1: idx + 1 + window]:
                candidate = self._clean_candidate(candidate)
                if candidate:
                    return candidate
        return None

    def _clean_candidate(self, candidate: str) -> Optional[str]:
        value = self._normalize(candidate)
        if not value:
            return None
        if value in IGNORED_TOKENS:
            return None
        if value.lower() in IGNORED_TOKENS:
            return None
        return value

    def _extract_company_name(self, page_title: Optional[str], ticker: str) -> Optional[str]:
        if not page_title:
            return None

        pattern = rf"^{re.escape(ticker.upper())}\s*-\s*(.*?)(?::|\||$)"
        match = re.search(pattern, page_title, flags=re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()