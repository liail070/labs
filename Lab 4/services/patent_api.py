"""Client for a public patent-information API with a local fallback."""

from __future__ import annotations

import csv
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests

LOGGER = logging.getLogger(__name__)
API_URL = "https://patentbrief.org/patents.json"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_DATA = PROJECT_ROOT / "data" / "patents_sample.csv"


@dataclass(slots=True)
class Patent:
    """Normalized patent record used by the bot."""

    number: str
    country: str
    title: str
    assignee: str
    year: int | None
    citations: int | None
    status: str
    url: str
    summary: str = ""

    def as_text(self) -> str:
        """Build a readable Telegram card."""
        year = str(self.year) if self.year else "не указан"
        citations = str(self.citations) if self.citations is not None else "нет данных"
        parts = [
            f"📄 <b>{_escape(self.title)}</b>",
            f"Номер: <code>{_escape(self.number)}</code>",
            f"Страна: {_escape(self.country or 'не указана')}",
            f"Правообладатель: {_escape(self.assignee or 'не указан')}",
            f"Год: {year} · Цитирования: {citations}",
            f"Статус: {_escape(self.status or 'не указан')}",
        ]
        if self.summary:
            parts.append(f"\n{_escape(self.summary[:500])}")
        if self.url:
            parts.append(f'\n<a href="{_escape(self.url)}">Открыть карточку патента</a>')
        return "\n".join(parts)


def _escape(value: str) -> str:
    """Escape characters that have a special meaning in Telegram HTML."""
    return (str(value).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def _normalize(record: dict[str, Any]) -> Patent:
    """Convert API fields to a stable internal representation."""
    number = str(record.get("patent_number") or record.get("number") or "—")
    year_value = record.get("grant_year") or record.get("year")
    try:
        year = int(year_value) if year_value else None
    except (TypeError, ValueError):
        year = None
    citations_value = record.get("times_cited") or record.get("citations")
    try:
        citations = int(citations_value) if citations_value is not None else None
    except (TypeError, ValueError):
        citations = None
    return Patent(
        number=number,
        country=str(record.get("country") or ""),
        title=str(record.get("title") or record.get("patent_title") or "Без названия"),
        assignee=str(record.get("assignee") or record.get("owner") or ""),
        year=year,
        citations=citations,
        status=str(record.get("status") or ""),
        url=str(record.get("url") or ""),
        summary=str(record.get("summary") or record.get("what_it_covers") or ""),
    )


class PatentAPI:
    """Search patents online; fall back to the bundled educational sample."""

    def __init__(self, timeout: int = 12) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "PatentCompassStudentBot/1.0"})
        self._cache: list[Patent] | None = None
        self.last_source = "api"

    def _load_online(self) -> list[Patent]:
        response = self.session.get(API_URL, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict):
            payload = payload.get("records", payload.get("patents", payload.get("results", [])))
        if not isinstance(payload, list):
            raise ValueError("API вернул данные в неожиданном формате")
        return [_normalize(item) for item in payload if isinstance(item, dict)]

    def _load_local(self) -> list[Patent]:
        records: list[Patent] = []
        with LOCAL_DATA.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                records.append(_normalize(row))
        return records

    def all_patents(self, force_refresh: bool = False) -> list[Patent]:
        """Combine online records with the bundled sample, even if API works."""
        if self._cache is not None and not force_refresh:
            return self._cache

        online_records: list[Patent] = []
        local_records: list[Patent] = []
        try:
            online_records = self._load_online()
        except (requests.RequestException, ValueError, OSError) as error:
            LOGGER.warning("Patent API unavailable; using local sample: %s", error)

        try:
            local_records = self._load_local()
        except (OSError, csv.Error) as error:
            LOGGER.exception("Could not load local patent sample: %s", error)

        # Keep online records first and add local examples not already present.
        combined: list[Patent] = []
        seen_numbers: set[str] = set()
        for patent in online_records + local_records:
            key = re.sub(r"\s+", "", patent.number).casefold()
            if key not in seen_numbers:
                combined.append(patent)
                seen_numbers.add(key)

        self._cache = combined
        if online_records and local_records:
            self.last_source = "API и локальная выборка"
        elif online_records:
            self.last_source = "API"
        else:
            self.last_source = "локальная демонстрационная выборка"
        return self._cache

    def search(self, query: str, limit: int = 10, country: str | None = None) -> list[Patent]:
        """Search by patent number, title, owner, country or summary."""
        normalized_query = query.casefold().strip()
        if not normalized_query:
            return []
        records = self.all_patents()
        found = []
        for patent in records:
            searchable = " ".join((patent.number, patent.title, patent.assignee,
                                   patent.country, patent.summary)).casefold()
            country_matches = not country or patent.country.casefold() == country.casefold()
            if normalized_query in searchable and country_matches:
                found.append(patent)
        return found[:max(1, min(limit, 100))]

    def get_by_number(self, number: str) -> Patent | None:
        """Find one patent by its publication or patent number."""
        cleaned = re.sub(r"\s+", "", number).casefold()
        for patent in self.all_patents():
            if re.sub(r"\s+", "", patent.number).casefold() == cleaned:
                return patent
        return None

    def source_description(self) -> str:
        return self.last_source
