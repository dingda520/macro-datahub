# -*- coding: utf-8 -*-
"""
Macro DataHub OneClick
A dependency-free Windows-friendly macroeconomic indicator query service.

Run:
    python app.py
Then open:
    http://127.0.0.1:8000

Implemented official public APIs:
- World Bank Indicators API
- U.S. Bureau of Labor Statistics Public Data API

No external Python package is required.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import statistics
import sys
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


PROJECT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = PROJECT_DIR / "frontend"
DATA_DIR = PROJECT_DIR / "data"
CACHE_DIR = PROJECT_DIR / "cache"
CACHE_DIR.mkdir(exist_ok=True)

REQUEST_TIMEOUT_SECONDS = 25


COUNTRIES: Dict[str, Dict[str, str]] = {
    "US": {"name_zh": "美国", "name_en": "United States", "iso2": "US", "iso3": "USA", "wb_code": "USA"},
    "CN": {"name_zh": "中国", "name_en": "China", "iso2": "CN", "iso3": "CHN", "wb_code": "CHN"},
    "DE": {"name_zh": "德国", "name_en": "Germany", "iso2": "DE", "iso3": "DEU", "wb_code": "DEU"},
    "JP": {"name_zh": "日本", "name_en": "Japan", "iso2": "JP", "iso3": "JPN", "wb_code": "JPN"},
    "GB": {"name_zh": "英国", "name_en": "United Kingdom", "iso2": "GB", "iso3": "GBR", "wb_code": "GBR"},
    "IN": {"name_zh": "印度", "name_en": "India", "iso2": "IN", "iso3": "IND", "wb_code": "IND"},
    "FR": {"name_zh": "法国", "name_en": "France", "iso2": "FR", "iso3": "FRA", "wb_code": "FRA"},
    "EA": {"name_zh": "欧元区", "name_en": "Euro Area", "iso2": "XC", "iso3": "EMU", "wb_code": "EMU"},
}

INDICATORS: Dict[str, Dict[str, Any]] = {
    "GDP_NOMINAL": {
        "indicator_name_zh": "名义 GDP",
        "indicator_name_en": "GDP, current US$",
        "frequency": ["A"],
        "unit": "current US$",
        "calculation": "level",
        "seasonal_adjustment": "NSA",
        "preferred_source": "World Bank",
        "description": "按现价美元计量的国内生产总值。",
    },
    "GDP_REAL_GROWTH": {
        "indicator_name_zh": "实际 GDP 增长率",
        "indicator_name_en": "GDP growth, annual %",
        "frequency": ["A"],
        "unit": "%",
        "calculation": "YoY",
        "seasonal_adjustment": "NSA",
        "preferred_source": "World Bank",
        "description": "按不变价格计算的年度 GDP 增长率。",
    },
    "EXPORTS": {
        "indicator_name_zh": "货物和服务出口",
        "indicator_name_en": "Exports of goods and services, current US$",
        "frequency": ["A"],
        "unit": "current US$",
        "calculation": "level",
        "seasonal_adjustment": "NSA",
        "preferred_source": "World Bank",
        "description": "货物和服务出口总额，现价美元。",
    },
    "IMPORTS": {
        "indicator_name_zh": "货物和服务进口",
        "indicator_name_en": "Imports of goods and services, current US$",
        "frequency": ["A"],
        "unit": "current US$",
        "calculation": "level",
        "seasonal_adjustment": "NSA",
        "preferred_source": "World Bank",
        "description": "货物和服务进口总额，现价美元。",
    },
    "TRADE_BALANCE": {
        "indicator_name_zh": "贸易差额",
        "indicator_name_en": "External balance on goods and services, current US$",
        "frequency": ["A"],
        "unit": "current US$",
        "calculation": "level",
        "seasonal_adjustment": "NSA",
        "preferred_source": "World Bank",
        "description": "货物和服务净出口，现价美元。",
    },
    "CPI_LEVEL": {
        "indicator_name_zh": "居民消费价格指数",
        "indicator_name_en": "Consumer Price Index, all urban consumers",
        "frequency": ["M"],
        "unit": "index, 1982-84=100",
        "calculation": "level",
        "seasonal_adjustment": "SA",
        "preferred_source": "BLS",
        "description": "美国城市消费者 CPI 指数。",
        "country_scope": ["US"],
    },
    "CPI_YOY": {
        "indicator_name_zh": "居民消费价格指数同比",
        "indicator_name_en": "Consumer Price Index YoY",
        "frequency": ["M"],
        "unit": "%",
        "calculation": "YoY",
        "seasonal_adjustment": "SA",
        "preferred_source": "BLS",
        "description": "由美国 CPI 指数计算得到的同比增速。",
        "country_scope": ["US"],
    },
    "UNEMP_RATE": {
        "indicator_name_zh": "失业率",
        "indicator_name_en": "Unemployment Rate",
        "frequency": ["M"],
        "unit": "%",
        "calculation": "level",
        "seasonal_adjustment": "SA",
        "preferred_source": "BLS",
        "description": "美国失业率，季调。",
        "country_scope": ["US"],
    },
    "NONFARM_PAYROLL": {
        "indicator_name_zh": "非农就业人数",
        "indicator_name_en": "All Employees, Total Nonfarm",
        "frequency": ["M"],
        "unit": "thousands of persons",
        "calculation": "level",
        "seasonal_adjustment": "SA",
        "preferred_source": "BLS",
        "description": "美国非农就业人数，季调。",
        "country_scope": ["US"],
    },
}

SOURCE_MAPPINGS: Dict[str, Dict[str, Any]] = {
    "GDP_NOMINAL": {
        "source": "World Bank",
        "organization": "World Bank",
        "dataset": "World Development Indicators",
        "source_series_code": "NY.GDP.MKTP.CD",
        "supported_countries": "all",
    },
    "GDP_REAL_GROWTH": {
        "source": "World Bank",
        "organization": "World Bank",
        "dataset": "World Development Indicators",
        "source_series_code": "NY.GDP.MKTP.KD.ZG",
        "supported_countries": "all",
    },
    "EXPORTS": {
        "source": "World Bank",
        "organization": "World Bank",
        "dataset": "World Development Indicators",
        "source_series_code": "NE.EXP.GNFS.CD",
        "supported_countries": "all",
    },
    "IMPORTS": {
        "source": "World Bank",
        "organization": "World Bank",
        "dataset": "World Development Indicators",
        "source_series_code": "NE.IMP.GNFS.CD",
        "supported_countries": "all",
    },
    "TRADE_BALANCE": {
        "source": "World Bank",
        "organization": "World Bank",
        "dataset": "World Development Indicators",
        "source_series_code": "NE.RSB.GNFS.CD",
        "supported_countries": "all",
    },
    "CPI_LEVEL": {
        "source": "BLS",
        "organization": "U.S. Bureau of Labor Statistics",
        "dataset": "Consumer Price Index",
        "source_series_code": "CUSR0000SA0",
        "supported_countries": ["US"],
    },
    "CPI_YOY": {
        "source": "BLS",
        "organization": "U.S. Bureau of Labor Statistics",
        "dataset": "Consumer Price Index",
        "source_series_code": "CUSR0000SA0",
        "supported_countries": ["US"],
        "derived_from": "CPI_LEVEL",
    },
    "UNEMP_RATE": {
        "source": "BLS",
        "organization": "U.S. Bureau of Labor Statistics",
        "dataset": "Labor Force Statistics",
        "source_series_code": "LNS14000000",
        "supported_countries": ["US"],
    },
    "NONFARM_PAYROLL": {
        "source": "BLS",
        "organization": "U.S. Bureau of Labor Statistics",
        "dataset": "Current Employment Statistics",
        "source_series_code": "CES0000000001",
        "supported_countries": ["US"],
    },
}


SAMPLE_QUERIES: List[Dict[str, str]] = [
    {"country": "US", "indicator_code": "CPI_YOY", "start_date": "2020-01", "end_date": "2025-12", "frequency": "M"},
    {"country": "US", "indicator_code": "CPI_LEVEL", "start_date": "2020-01", "end_date": "2025-12", "frequency": "M"},
    {"country": "US", "indicator_code": "UNEMP_RATE", "start_date": "2020-01", "end_date": "2025-12", "frequency": "M"},
    {"country": "US", "indicator_code": "NONFARM_PAYROLL", "start_date": "2020-01", "end_date": "2025-12", "frequency": "M"},
    {"country": "US", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "CN", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "DE", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "JP", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "GB", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "IN", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "FR", "indicator_code": "GDP_REAL_GROWTH", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "CN", "indicator_code": "GDP_REAL_GROWTH", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "DE", "indicator_code": "EXPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "JP", "indicator_code": "EXPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "GB", "indicator_code": "IMPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "IN", "indicator_code": "IMPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "US", "indicator_code": "TRADE_BALANCE", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "CN", "indicator_code": "TRADE_BALANCE", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "DE", "indicator_code": "TRADE_BALANCE", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "EA", "indicator_code": "GDP_NOMINAL", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "EA", "indicator_code": "GDP_REAL_GROWTH", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "FR", "indicator_code": "EXPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "FR", "indicator_code": "IMPORTS", "start_date": "2018", "end_date": "2024", "frequency": "A"},
    {"country": "GB", "indicator_code": "TRADE_BALANCE", "start_date": "2018", "end_date": "2024", "frequency": "A"},
]


def cache_path(namespace: str, key: str) -> Path:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return CACHE_DIR / f"{namespace}_{digest}.json"


def cache_get(namespace: str, key: str) -> Optional[Any]:
    path = cache_path(namespace, key)
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def cache_set(namespace: str, key: str, value: Any) -> None:
    path = cache_path(namespace, key)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def http_json_get(url: str, namespace: str) -> Any:
    cached = cache_get(namespace, url)
    if cached is not None:
        return cached

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "MacroDataHubOneClick/1.0",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
        data = resp.read().decode("utf-8")
        raw = json.loads(data)
        cache_set(namespace, url, raw)
        return raw


def http_json_post(url: str, payload: Dict[str, Any], namespace: str) -> Any:
    cache_key = url + "|" + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    cached = cache_get(namespace, cache_key)
    if cached is not None:
        return cached

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "User-Agent": "MacroDataHubOneClick/1.0",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
        data = resp.read().decode("utf-8")
        raw = json.loads(data)
        cache_set(namespace, cache_key, raw)
        return raw


def parse_year(value: str) -> int:
    if not value:
        return datetime.today().year
    return int(str(value)[:4])


def normalize_month(value: str) -> str:
    value = str(value)
    if len(value) == 4:
        return f"{value}-01"
    parts = value.split("-")
    if len(parts) >= 2:
        return f"{int(parts[0]):04d}-{int(parts[1]):02d}"
    return value


def in_range(period: str, start_date: Optional[str], end_date: Optional[str]) -> bool:
    if start_date:
        start = normalize_month(start_date) if "-" in period else str(start_date)[:4]
        if period < start[: len(period)]:
            return False
    if end_date:
        end = normalize_month(end_date) if "-" in period else str(end_date)[:4]
        if period > end[: len(period)]:
            return False
    return True


def month_range(start: str, end: str) -> List[str]:
    y, m = map(int, normalize_month(start).split("-")[:2])
    ey, em = map(int, normalize_month(end).split("-")[:2])
    out: List[str] = []
    while (y, m) <= (ey, em):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y += 1
            m = 1
    return out


def year_range(start: str, end: str) -> List[str]:
    sy = int(str(start)[:4])
    ey = int(str(end)[:4])
    return [str(y) for y in range(sy, ey + 1)]


def robust_outlier_count(values: List[Optional[float]]) -> int:
    clean = [float(v) for v in values if v is not None and isinstance(v, (int, float))]
    if len(clean) < 8:
        return 0
    diffs = [clean[i] - clean[i - 1] for i in range(1, len(clean))]
    if len(diffs) < 6:
        return 0
    med = statistics.median(diffs)
    mad = statistics.median([abs(x - med) for x in diffs])
    if mad == 0:
        return 0
    return sum(1 for x in diffs if abs(x - med) / mad > 8)


def build_quality_report(observations: List[Dict[str, Any]], frequency: str, unit: str, source: Dict[str, Any]) -> Dict[str, Any]:
    dates = [str(o.get("date")) for o in observations if o.get("date") is not None]
    duplicate_records = len(dates) - len(set(dates))

    missing_periods: List[str] = []
    if dates:
        sorted_dates = sorted(set(dates))
        if frequency == "M" and "-" in sorted_dates[0] and "-" in sorted_dates[-1]:
            expected = set(month_range(sorted_dates[0], sorted_dates[-1]))
            missing_periods = sorted(expected - set(sorted_dates))
        elif frequency == "A":
            expected = set(year_range(sorted_dates[0], sorted_dates[-1]))
            missing_periods = sorted(expected - set(sorted_dates))

    source_ok = bool(source.get("organization") and source.get("dataset") and source.get("source_series_code"))
    outliers = robust_outlier_count([o.get("value") for o in observations])

    checks = {
        "observation_count": len(observations),
        "missing_periods": missing_periods[:20],
        "missing_period_count": len(missing_periods),
        "duplicate_records": duplicate_records,
        "outlier_count": outliers,
        "unit_consistent": bool(unit),
        "traceable_source": source_ok,
        "checked_at": datetime.utcnow().date().isoformat(),
    }
    checks["passed"] = (
        len(observations) > 0
        and duplicate_records == 0
        and bool(unit)
        and source_ok
    )
    return checks


def build_error_response(country: str, indicator_code: str, start_date: str, end_date: str, frequency: str, code: str, message: str, detail: Any = None) -> Dict[str, Any]:
    return {
        "request": {
            "country": country,
            "indicator_code": indicator_code,
            "start_date": start_date,
            "end_date": end_date,
            "frequency": frequency,
        },
        "series": None,
        "quality_report": None,
        "error": {
            "code": code,
            "message": message,
            "detail": detail,
        },
    }


def standardize_series(country: str, indicator_code: str, start_date: str, end_date: str, frequency: str, observations: List[Dict[str, Any]], source_url: str) -> Dict[str, Any]:
    country_info = COUNTRIES[country]
    indicator_info = INDICATORS[indicator_code]
    mapping = SOURCE_MAPPINGS[indicator_code]
    source = {
        "organization": mapping["organization"],
        "dataset": mapping["dataset"],
        "source_series_code": mapping["source_series_code"],
        "source_url": source_url,
    }
    if "derived_from" in mapping:
        source["derived_from"] = mapping["derived_from"]

    observations = sorted(observations, key=lambda x: str(x.get("date", "")))

    series = {
        "series_id": f"{country}.{indicator_code}.{frequency}",
        "indicator_code": indicator_code,
        "indicator_name_zh": indicator_info["indicator_name_zh"],
        "indicator_name_en": indicator_info["indicator_name_en"],
        "country_name_zh": country_info["name_zh"],
        "country_name_en": country_info["name_en"],
        "country_code": country,
        "frequency": frequency,
        "unit": indicator_info["unit"],
        "seasonal_adjustment": indicator_info["seasonal_adjustment"],
        "calculation": indicator_info["calculation"],
        "source": source,
        "last_updated": datetime.utcnow().date().isoformat(),
        "observations": observations,
    }

    return {
        "request": {
            "country": country,
            "indicator_code": indicator_code,
            "start_date": start_date,
            "end_date": end_date,
            "frequency": frequency,
        },
        "series": series,
        "quality_report": build_quality_report(observations, frequency, indicator_info["unit"], source),
        "error": None,
    }


def fetch_worldbank(country: str, indicator_code: str, start_date: str, end_date: str, frequency: str) -> Dict[str, Any]:
    if frequency != "A":
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "unsupported_frequency", "World Bank V1 supports annual frequency A only.")
    if country not in COUNTRIES:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "unsupported_country", f"Unsupported country: {country}")

    source_code = SOURCE_MAPPINGS[indicator_code]["source_series_code"]
    wb_country = COUNTRIES[country]["wb_code"]
    start_year = parse_year(start_date)
    end_year = parse_year(end_date)
    url = (
        f"https://api.worldbank.org/v2/country/{urllib.parse.quote(wb_country)}/indicator/{urllib.parse.quote(source_code)}"
        f"?format=json&date={start_year}:{end_year}&per_page=20000"
    )

    try:
        raw = http_json_get(url, "worldbank")
    except Exception as exc:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "source_request_failed", "World Bank API request failed.", str(exc))

    if not isinstance(raw, list) or len(raw) < 2:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "source_format_error", "World Bank API returned unexpected format.", raw)

    observations: List[Dict[str, Any]] = []
    for item in raw[1] or []:
        date = str(item.get("date"))
        value = item.get("value")
        if value is None:
            continue
        if not in_range(date, str(start_year), str(end_year)):
            continue
        observations.append({
            "date": date,
            "value": float(value),
            "status": "final",
        })

    return standardize_series(country, indicator_code, start_date, end_date, frequency, observations, url)


def parse_bls_observations(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    series_list = raw.get("Results", {}).get("series", [])
    if not series_list:
        raise ValueError("BLS response contains no series.")
    data = series_list[0].get("data", [])
    observations: List[Dict[str, Any]] = []
    for item in data:
        period = item.get("period")
        if not period or not str(period).startswith("M") or period == "M13":
            continue
        year = int(item["year"])
        month = int(str(period)[1:])
        date = f"{year:04d}-{month:02d}"
        value_raw = item.get("value")
        if value_raw is None:
            continue
        footnotes = item.get("footnotes", [])
        status = "preliminary" if any(isinstance(f, dict) and f.get("code") == "P" for f in footnotes) else "final"
        observations.append({
            "date": date,
            "value": float(str(value_raw).replace(",", "")),
            "status": status,
        })
    return sorted(observations, key=lambda x: x["date"])


def compute_yoy(observations: List[Dict[str, Any]], start_date: str, end_date: str) -> List[Dict[str, Any]]:
    by_date = {o["date"]: o for o in observations}
    out: List[Dict[str, Any]] = []
    for o in observations:
        year = int(o["date"][:4])
        month = o["date"][5:7]
        prev_date = f"{year - 1:04d}-{month}"
        prev = by_date.get(prev_date)
        if prev and prev["value"] not in (0, None):
            yoy = (float(o["value"]) / float(prev["value"]) - 1.0) * 100.0
            if in_range(o["date"], start_date, end_date):
                out.append({
                    "date": o["date"],
                    "value": round(yoy, 4),
                    "status": o.get("status", "final"),
                    "derived": {
                        "method": "YoY = current index / same month previous year - 1",
                        "base_date": prev_date,
                    },
                })
    return out


def fetch_bls(country: str, indicator_code: str, start_date: str, end_date: str, frequency: str) -> Dict[str, Any]:
    if country != "US":
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "unsupported_country", "BLS indicators in V1 support US only.")
    if frequency != "M":
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "unsupported_frequency", "BLS indicators in V1 support monthly frequency M only.")

    mapping = SOURCE_MAPPINGS[indicator_code]
    series_id = mapping["source_series_code"]
    start_year = parse_year(start_date)
    end_year = parse_year(end_date)
    fetch_start_year = start_year - 1 if indicator_code == "CPI_YOY" else start_year
    url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    payload = {
        "seriesid": [series_id],
        "startyear": str(fetch_start_year),
        "endyear": str(end_year),
    }

    try:
        raw = http_json_post(url, payload, "bls")
    except Exception as exc:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "source_request_failed", "BLS API request failed.", str(exc))

    if raw.get("status") != "REQUEST_SUCCEEDED":
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "source_status_error", "BLS API did not return REQUEST_SUCCEEDED.", raw)

    try:
        parsed = parse_bls_observations(raw)
    except Exception as exc:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "source_format_error", "BLS API returned unexpected format.", str(exc))

    if indicator_code == "CPI_YOY":
        observations = compute_yoy(parsed, start_date, end_date)
    else:
        observations = [o for o in parsed if in_range(o["date"], start_date, end_date)]

    return standardize_series(country, indicator_code, start_date, end_date, frequency, observations, url)


def query_series(country: str, indicator_code: str, start_date: str, end_date: str, frequency: str) -> Dict[str, Any]:
    country = (country or "").upper().strip()
    indicator_code = (indicator_code or "").upper().strip()
    frequency = (frequency or "").upper().strip()

    if country not in COUNTRIES:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "validation_error", f"Unknown country code: {country}")

    if indicator_code not in INDICATORS:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "validation_error", f"Unknown indicator_code: {indicator_code}")

    indicator = INDICATORS[indicator_code]
    if frequency not in indicator["frequency"]:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "validation_error", f"{indicator_code} does not support frequency {frequency}. Supported: {indicator['frequency']}")

    scope = indicator.get("country_scope")
    if scope and country not in scope:
        return build_error_response(country, indicator_code, start_date, end_date, frequency, "validation_error", f"{indicator_code} supports countries {scope} in V1.")

    source = SOURCE_MAPPINGS[indicator_code]["source"]
    if source == "World Bank":
        return fetch_worldbank(country, indicator_code, start_date, end_date, frequency)
    if source == "BLS":
        return fetch_bls(country, indicator_code, start_date, end_date, frequency)
    return build_error_response(country, indicator_code, start_date, end_date, frequency, "unsupported_source", f"Unsupported source: {source}")


def export_dictionary_csv_files() -> None:
    indicator_file = DATA_DIR / "indicator_dictionary.csv"
    source_file = DATA_DIR / "source_mapping.csv"
    country_file = DATA_DIR / "country_dictionary.csv"

    with indicator_file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "indicator_code", "indicator_name_zh", "indicator_name_en", "frequency", "unit",
            "calculation", "seasonal_adjustment", "preferred_source", "description"
        ])
        writer.writeheader()
        for code, info in INDICATORS.items():
            row = {
                "indicator_code": code,
                "indicator_name_zh": info["indicator_name_zh"],
                "indicator_name_en": info["indicator_name_en"],
                "frequency": "/".join(info["frequency"]),
                "unit": info["unit"],
                "calculation": info["calculation"],
                "seasonal_adjustment": info["seasonal_adjustment"],
                "preferred_source": info["preferred_source"],
                "description": info["description"],
            }
            writer.writerow(row)

    with source_file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "indicator_code", "source", "organization", "dataset", "source_series_code", "supported_countries", "derived_from"
        ])
        writer.writeheader()
        for code, m in SOURCE_MAPPINGS.items():
            writer.writerow({
                "indicator_code": code,
                "source": m.get("source", ""),
                "organization": m.get("organization", ""),
                "dataset": m.get("dataset", ""),
                "source_series_code": m.get("source_series_code", ""),
                "supported_countries": json.dumps(m.get("supported_countries"), ensure_ascii=False),
                "derived_from": m.get("derived_from", ""),
            })

    with country_file.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["country_code", "name_zh", "name_en", "iso2", "iso3", "wb_code"])
        writer.writeheader()
        for code, info in COUNTRIES.items():
            writer.writerow({"country_code": code, **info})

    (PROJECT_DIR / "examples" / "sample_queries.json").write_text(
        json.dumps({"queries": SAMPLE_QUERIES}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def json_response(handler: SimpleHTTPRequestHandler, obj: Any, status: int = 200) -> None:
    body = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def html_response(handler: SimpleHTTPRequestHandler, html: str, status: int = 200) -> None:
    body = html.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_request_body(handler: SimpleHTTPRequestHandler) -> bytes:
    length = int(handler.headers.get("Content-Length", "0") or 0)
    return handler.rfile.read(length) if length else b""


def api_docs_html() -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>Macro DataHub API Docs</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Microsoft YaHei',sans-serif;margin:0;background:#f6f8fb;color:#111827}}
main{{max-width:980px;margin:32px auto;background:white;padding:28px;border-radius:18px;box-shadow:0 10px 30px rgba(15,23,42,.08)}}
code,pre{{background:#0b1220;color:#dbeafe;border-radius:12px;padding:12px;display:block;overflow:auto}}
a{{color:#2563eb}}
table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{border:1px solid #e5e7eb;padding:8px;text-align:left}}th{{background:#f9fafb}}
</style>
</head>
<body><main>
<h1>Macro DataHub API Docs</h1>
<p>本服务为零依赖版本，使用 Python 标准库实现 HTTP API。首页：<a href="/">/</a></p>
<h2>GET /health</h2>
<pre>http://127.0.0.1:8000/health</pre>
<h2>GET /countries</h2>
<pre>http://127.0.0.1:8000/countries</pre>
<h2>GET /indicators</h2>
<pre>http://127.0.0.1:8000/indicators</pre>
<h2>GET /series</h2>
<pre>http://127.0.0.1:8000/series?country=US&indicator_code=CPI_YOY&start_date=2020-01&end_date=2025-12&frequency=M</pre>
<h2>POST /batch-query</h2>
<pre>{{
  "queries": [
    {{"country":"US","indicator_code":"CPI_YOY","start_date":"2020-01","end_date":"2025-12","frequency":"M"}},
    {{"country":"CN","indicator_code":"GDP_NOMINAL","start_date":"2018","end_date":"2024","frequency":"A"}}
  ]
}}</pre>
<h2>已实现指标</h2>
<table><tr><th>indicator_code</th><th>中文名</th><th>频率</th><th>来源</th></tr>
{''.join(f"<tr><td>{code}</td><td>{info['indicator_name_zh']}</td><td>{'/'.join(info['frequency'])}</td><td>{SOURCE_MAPPINGS[code]['organization']}</td></tr>" for code, info in INDICATORS.items())}
</table>
</main></body></html>"""


class MacroHandler(SimpleHTTPRequestHandler):
    server_version = "MacroDataHubOneClick/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        sys.stdout.write("[%s] %s\n" % (datetime.now().strftime("%H:%M:%S"), format % args))

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            params = urllib.parse.parse_qs(parsed.query)

            if path == "/":
                index = FRONTEND_DIR / "index.html"
                html_response(self, index.read_text(encoding="utf-8"))
                return

            if path == "/api-docs" or path == "/docs":
                html_response(self, api_docs_html())
                return

            if path == "/health":
                json_response(self, {
                    "status": "ok",
                    "service": "macro-datahub-oneclick",
                    "version": "1.0.0",
                    "python": sys.version.split()[0],
                    "implemented_sources": ["World Bank", "BLS"],
                    "no_external_packages": True,
                })
                return

            if path == "/countries":
                json_response(self, {"countries": [{"country_code": code, **info} for code, info in sorted(COUNTRIES.items())]})
                return

            if path == "/indicators":
                rows = []
                for code, info in sorted(INDICATORS.items()):
                    mapping = SOURCE_MAPPINGS.get(code, {})
                    rows.append({
                        "indicator_code": code,
                        **info,
                        "source": mapping.get("source"),
                        "organization": mapping.get("organization"),
                        "dataset": mapping.get("dataset"),
                        "source_series_code": mapping.get("source_series_code"),
                        "supported_countries": mapping.get("supported_countries"),
                    })
                json_response(self, {"indicators": rows})
                return

            if path == "/sample-queries":
                json_response(self, {"queries": SAMPLE_QUERIES})
                return

            if path == "/series":
                country = params.get("country", ["US"])[0]
                indicator_code = params.get("indicator_code", ["CPI_YOY"])[0]
                start_date = params.get("start_date", ["2020-01"])[0]
                end_date = params.get("end_date", ["2025-12"])[0]
                frequency = params.get("frequency", ["M"])[0]
                result = query_series(country, indicator_code, start_date, end_date, frequency)
                json_response(self, result)
                return

            file_path = (FRONTEND_DIR / path.lstrip("/")).resolve()
            if file_path.exists() and file_path.is_file() and str(file_path).startswith(str(FRONTEND_DIR.resolve())):
                content = file_path.read_bytes()
                self.send_response(200)
                if file_path.suffix.lower() == ".css":
                    self.send_header("Content-Type", "text/css; charset=utf-8")
                elif file_path.suffix.lower() == ".js":
                    self.send_header("Content-Type", "application/javascript; charset=utf-8")
                else:
                    self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(content)))
                self.end_headers()
                self.wfile.write(content)
                return

            json_response(self, {"error": {"code": "not_found", "message": f"Path not found: {path}"}}, status=404)

        except Exception as exc:
            json_response(self, {
                "error": {
                    "code": "internal_server_error",
                    "message": str(exc),
                    "traceback": traceback.format_exc(),
                }
            }, status=500)

    def do_POST(self) -> None:
        try:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/batch-query":
                raw = read_request_body(self)
                payload = json.loads(raw.decode("utf-8") or "{}")
                queries = payload.get("queries", [])
                results = []
                for q in queries:
                    results.append(query_series(
                        q.get("country", ""),
                        q.get("indicator_code", ""),
                        q.get("start_date", ""),
                        q.get("end_date", ""),
                        q.get("frequency", ""),
                    ))
                json_response(self, {"count": len(results), "results": results})
                return

            json_response(self, {"error": {"code": "not_found", "message": f"Path not found: {path}"}}, status=404)
        except Exception as exc:
            json_response(self, {
                "error": {
                    "code": "internal_server_error",
                    "message": str(exc),
                    "traceback": traceback.format_exc(),
                }
            }, status=500)


def find_free_server(start_port: int = 8000, max_tries: int = 10, host: str = "127.0.0.1") -> Tuple[ThreadingHTTPServer, int]:
    """Find a free local port for desktop use. Cloud hosts should pass PORT explicitly."""
    last_error: Optional[Exception] = None
    for port in range(start_port, start_port + max_tries):
        try:
            server = ThreadingHTTPServer((host, port), MacroHandler)
            return server, port
        except OSError as exc:
            last_error = exc
    raise RuntimeError(f"Could not bind to ports {start_port}-{start_port + max_tries - 1}: {last_error}")


def main() -> None:
    export_dictionary_csv_files()

    # Local desktop default: 127.0.0.1:8000.
    # Cloud deployment default: HOST=0.0.0.0 and PORT provided by the platform.
    host = os.environ.get("HOST", "127.0.0.1")
    port_env = os.environ.get("PORT")

    if port_env:
        port = int(port_env)
        server = ThreadingHTTPServer((host, port), MacroHandler)
    else:
        server, port = find_free_server(8000, 10, host)

    public_host = "127.0.0.1" if host == "0.0.0.0" else host
    url = f"http://{public_host}:{port}"

    print("=" * 64)
    print("Macro DataHub OneClick started")
    print("=" * 64)
    print(f"Python: {sys.executable}")
    print(f"Bind:   {host}:{port}")
    print(f"Home:   {url}")
    print(f"Docs:   {url}/docs")
    print("Press Ctrl+C to stop.")
    print("=" * 64)

    # Only auto-open browser for local desktop runs.
    if host in ("127.0.0.1", "localhost") and os.environ.get("NO_BROWSER") != "1":
        def open_browser() -> None:
            time.sleep(1.2)
            try:
                webbrowser.open(url)
            except Exception:
                pass
        threading.Thread(target=open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
