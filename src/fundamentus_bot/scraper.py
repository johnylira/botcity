from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from bs4 import BeautifulSoup
from botcity.web import Browser, By, WebBot
from botcity.web.browsers.chrome import default_options

from .config import settings


@dataclass
class DetailRow:
    ticker: str
    url: str
    collected_at_utc: str
    empresa: Optional[str] = None
    setor: Optional[str] = None
    subsetor: Optional[str] = None
    cotacao: Optional[str] = None
    data_ultima_cotacao: Optional[str] = None
    min_52_semanas: Optional[str] = None
    max_52_semanas: Optional[str] = None
    valor_mercado: Optional[str] = None
    valor_firma: Optional[str] = None
    nro_acoes: Optional[str] = None
    pl: Optional[str] = None
    pvp: Optional[str] = None
    peg_ratio: Optional[str] = None
    psr: Optional[str] = None
    div_yield: Optional[str] = None
    margem_bruta: Optional[str] = None
    margem_ebit: Optional[str] = None
    margem_liquida: Optional[str] = None
    ebit_ativo: Optional[str] = None
    roic: Optional[str] = None
    roe: Optional[str] = None
    liquidez_corrente: Optional[str] = None
    div_bruta_patrim: Optional[str] = None
    giro_ativos: Optional[str] = None
    raw_html_file: Optional[str] = None
    screenshot_file: Optional[str] = None


class FundamentusScraper:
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
        options.add_argument("--window-size=1440,2200")
        options.add_argument(f"--user-agent={self.settings.user_agent}")

        bot.options = options
        return bot

    def run(self) -> None:
        try:
            listing_df = self.scrape_listing()
            listing_csv = self.settings.output_dir / "fundamentus_resultado.csv"
            listing_json = self.settings.output_dir / "fundamentus_resultado.json"

            listing_df.to_csv(listing_csv, index=False, encoding="utf-8-sig")
            listing_df.to_json(listing_json, orient="records", force_ascii=False, indent=2)

            if self.settings.collect_details:
                details = [asdict(self.scrape_detail(ticker)) for ticker in self.settings.detail_tickers]
                details_df = pd.DataFrame(details)
                details_csv = self.settings.output_dir / "fundamentus_detalhes.csv"
                details_json = self.settings.output_dir / "fundamentus_detalhes.json"
                details_df.to_csv(details_csv, index=False, encoding="utf-8-sig")
                details_df.to_json(details_json, orient="records", force_ascii=False, indent=2)
        finally:
            self.bot.stop_browser()

    def scrape_listing(self) -> pd.DataFrame:
        self.bot.browse(self.settings.list_url)
        self.bot.set_screen_resolution(self.settings.window_width, self.settings.window_height)
        self.bot.find_element("body", By.CSS_SELECTOR, waiting_time=self.settings.timeout_ms, ensure_visible=True)
        self.bot.wait(self.settings.wait_after_open_ms)

        html = self.bot.driver.page_source
        raw_file = self.settings.output_dir / "raw" / "resultado.html"
        raw_file.write_text(html, encoding="utf-8")

        screenshot_file = self.settings.output_dir / "screenshots" / "resultado.png"
        self.bot.get_screenshot(str(screenshot_file))

        tables = pd.read_html(StringIO(html), decimal=",", thousands=".")
        if not tables:
            raise RuntimeError("Nenhuma tabela encontrada em resultado.php")

        df = self._normalize_listing_table(tables[0])
        df["source_url"] = self.settings.list_url
        df["collected_at_utc"] = datetime.now(timezone.utc).isoformat()
        df["raw_html_file"] = str(raw_file)
        df["screenshot_file"] = str(screenshot_file)
        return df

    def _normalize_listing_table(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [" ".join([str(part).strip() for part in col if str(part).strip()]) for col in df.columns]

        df.columns = [self._slugify_column(col) for col in df.columns]
        return df

    def scrape_detail(self, ticker: str) -> DetailRow:
        url = self.settings.details_url.format(ticker=ticker.upper())
        self.bot.browse(url)
        self.bot.set_screen_resolution(self.settings.window_width, self.settings.window_height)
        self.bot.find_element("body", By.CSS_SELECTOR, waiting_time=self.settings.timeout_ms, ensure_visible=True)
        self.bot.wait(self.settings.wait_after_open_ms)

        html = self.bot.driver.page_source
        raw_file = self.settings.output_dir / "details" / f"{ticker.lower()}.html"
        raw_file.write_text(html, encoding="utf-8")

        screenshot_file = self.settings.output_dir / "screenshots" / f"{ticker.lower()}_detalhe.png"
        self.bot.get_screenshot(str(screenshot_file))

        soup = BeautifulSoup(html, "lxml")
        mapping = self._extract_detail_pairs(soup)

        return DetailRow(
            ticker=ticker.upper(),
            url=url,
            collected_at_utc=datetime.now(timezone.utc).isoformat(),
            empresa=mapping.get("empresa"),
            setor=mapping.get("setor"),
            subsetor=mapping.get("subsetor"),
            cotacao=mapping.get("cotacao"),
            data_ultima_cotacao=mapping.get("data_ultima_cotacao"),
            min_52_semanas=mapping.get("min_52_semanas"),
            max_52_semanas=mapping.get("max_52_semanas"),
            valor_mercado=mapping.get("valor_de_mercado"),
            valor_firma=mapping.get("valor_da_firma"),
            nro_acoes=mapping.get("nro_acoes"),
            pl=mapping.get("pl"),
            pvp=mapping.get("pvp"),
            peg_ratio=mapping.get("peg_ratio"),
            psr=mapping.get("psr"),
            div_yield=mapping.get("div_yield"),
            margem_bruta=mapping.get("margem_bruta"),
            margem_ebit=mapping.get("margem_ebit"),
            margem_liquida=mapping.get("margem_liquida"),
            ebit_ativo=mapping.get("ebit_ativo"),
            roic=mapping.get("roic"),
            roe=mapping.get("roe"),
            liquidez_corrente=mapping.get("liquidez_corr"),
            div_bruta_patrim=mapping.get("div_br_patrim"),
            giro_ativos=mapping.get("giro_ativos"),
            raw_html_file=str(raw_file),
            screenshot_file=str(screenshot_file),
        )

    def _extract_detail_pairs(self, soup: BeautifulSoup) -> Dict[str, str]:
        pairs: Dict[str, str] = {}

        for table in soup.find_all("table"):
            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all(["td", "th"])
                texts = [self._clean_text(cell.get_text(" ", strip=True)) for cell in cells]
                texts = [t for t in texts if t]
                if len(texts) < 2:
                    continue

                i = 0
                while i + 1 < len(texts):
                    label = self._slugify_column(texts[i])
                    value = texts[i + 1]
                    if label and value and label not in pairs:
                        pairs[label] = value
                    i += 2

        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        if title:
            pairs.setdefault("empresa", title)

        return pairs

    def _slugify_column(self, value: str) -> str:
        value = value.strip().lower()
        replacements = {
            " ": "_",
            "/": "_",
            ".": "",
            "-": "_",
            "%": "percent",
            "(": "",
            ")": "",
            ":": "",
            ",": "",
        }
        for old, new in replacements.items():
            value = value.replace(old, new)

        accents = {
            "á": "a", "à": "a", "â": "a", "ã": "a",
            "é": "e", "ê": "e",
            "í": "i",
            "ó": "o", "ô": "o", "õ": "o",
            "ú": "u",
            "ç": "c",
        }
        for old, new in accents.items():
            value = value.replace(old, new)

        while "__" in value:
            value = value.replace("__", "_")
        return value.strip("_")

    @staticmethod
    def _clean_text(text: str) -> str:
        return " ".join(text.split())