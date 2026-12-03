"""Логика сравнения текстовых документов."""

from dataclasses import dataclass
import difflib
import re
from typing import List


@dataclass
class ComparisonResult:
    """Результат сравнения двух текстов."""

    diff_lines: List[str]
    added: int
    removed: int
    changed: int
    equal: bool
    report: str


def normalize_text(text: str, ignore_case: bool, ignore_whitespace: bool) -> str:
    """Нормализовать текст согласно выбранным настройкам."""
    if ignore_case:
        text = text.casefold()
    if ignore_whitespace:
        text = re.sub(r"\s+", " ", text).strip()
    return text


def compare_texts(
    first_text: str,
    second_text: str,
    mode: str = "Построчно",
    ignore_case: bool = False,
    ignore_whitespace: bool = False,
) -> ComparisonResult:
    """Сравнить два текста и сформировать подробный diff-отчёт."""
    first_normalized = normalize_text(first_text, ignore_case, ignore_whitespace)
    second_normalized = normalize_text(second_text, ignore_case, ignore_whitespace)

    if mode == "Пословно":
        first_units = first_normalized.split()
        second_units = second_normalized.split()
        diff = list(difflib.unified_diff(
            first_units, second_units,
            fromfile="Файл 1", tofile="Файл 2",
            lineterm="", n=3,
        ))
    elif mode == "Посимвольно":
        first_units = list(first_normalized)
        second_units = list(second_normalized)
        diff = list(difflib.unified_diff(
            first_units, second_units,
            fromfile="Файл 1", tofile="Файл 2",
            lineterm="", n=3,
        ))
    else:
        first_units = first_normalized.splitlines()
        second_units = second_normalized.splitlines()
        diff = list(difflib.unified_diff(
            first_units, second_units,
            fromfile="Файл 1", tofile="Файл 2",
            lineterm="", n=3,
        ))

    added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    changed = min(added, removed)

    if not diff:
        diff = ["Файлы полностью совпадают."]
    report = "\n".join(diff)
    return ComparisonResult(
        diff_lines=diff,
        added=added,
        removed=removed,
        changed=changed,
        equal=first_normalized == second_normalized,
        report=report,
    )
