"""Операции чтения и сохранения текстовых файлов."""

from pathlib import Path
from typing import Tuple


SUPPORTED_ENCODINGS = ("utf-8-sig", "utf-8", "cp1251", "cp866", "latin-1")


def read_text_file(file_path: str) -> Tuple[str, str]:
    """Прочитать файл, последовательно проверяя распространённые кодировки."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Файл не найден: {path}")
    if not path.is_file():
        raise IsADirectoryError(f"Указанный путь не является файлом: {path}")

    last_error = None
    for encoding in SUPPORTED_ENCODINGS:
        try:
            return path.read_text(encoding=encoding), encoding
        except UnicodeDecodeError as error:
            last_error = error
        except OSError as error:
            raise OSError(f"Не удалось прочитать файл «{path}»: {error}") from error

    raise UnicodeError(f"Не удалось определить кодировку файла «{path}».") from last_error


def save_report(file_path: str, content: str) -> None:
    """Сохранить отчёт в UTF-8."""
    path = Path(file_path)
    try:
        path.write_text(content, encoding="utf-8")
    except OSError as error:
        raise OSError(f"Не удалось сохранить отчёт: {error}") from error
