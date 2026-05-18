"""
Очистка адреса: локации из белого списка + улица/дом (детали адреса).

Фрагменты разделяются запятой. Города/МО/Лен. Обл. приводятся к канону.
Фрагменты, похожие на улицу, дом, квартиру, строение, — сохраняются как есть.
Регионы и прочий «мусор» без совпадения со списком отбрасываются.
Без хотя бы одной локации из whitelist — возвращается None.

Example:
    >>> from utils.address_cleaner import clean_address
    >>> clean_address("Республика Татарстан, г. Казань, ул. Баумана")
    'Казань, ул. Баумана'
    >>> clean_address("Московская область, г. Подольск, ул. Ленина")
    'МО, ул. Ленина'
"""

from __future__ import annotations

import logging
import re
from typing import Final, Optional

logger = logging.getLogger(__name__)

# Канонические строки (как в бизнес-списке)
ALLOWED_LOCATIONS: Final[tuple[str, ...]] = (
    "Владивосток",
    "Екатеринбург",
    "МО",
    "Махачкала",
    "Новосибирск",
    "Омск",
    "Пермь",
    "Санкт-Петербург",
    "Уфа",
    "Ярославль",
    "Воронеж",
    "Иркутск",
    "Казань",
    "Калининград",
    "Кемерово",
    "Киров",
    "Краснодар",
    "Курск",
    "Лен. Обл.",
    "Липецк",
    "Москва",
    "Нижний Новгород",
    "Новокузнецк",
    "Оренбург",
    "Ростов-на-Дону",
    "Самара",
    "Саратов",
    "Сочи",
    "Тольятти",
    "Тюмень",
    "Чебоксары",
    "Челябинск",
    "Красноярск",
    "Пенза",
    "Тула",
    "Астрахань",
    "Барнаул",
    "Ижевск",
    "Томск",
    "Ульяновск",
    "Хабаровск",
    "Волгоград",
    "Рязань",
)

# Нормализованный ключ -> канон (алиасы и дубликаты канона)
_EXTRA_ALIASES: Final[dict[str, str]] = {
    "московская область": "МО",
    "московская обл": "МО",
    "московская обл.": "МО",
    "ленинградская область": "Лен. Обл.",
    "ленинградская обл": "Лен. Обл.",
    "ленинградская обл.": "Лен. Обл.",
    "лен. обл": "Лен. Обл.",
    "лен.обл": "Лен. Обл.",
    "лен. обл.": "Лен. Обл.",
    "спб": "Санкт-Петербург",
    "санкт петербург": "Санкт-Петербург",
    "санкт-петербург": "Санкт-Петербург",
    "нижний новгород": "Нижний Новгород",
    "ростов на дону": "Ростов-на-Дону",
    "ростов-на-дону": "Ростов-на-Дону",
}

# Префиксы населённых пунктов в начале фрагмента (без «д.» — иначе съедается «д. 10»)
_PREFIX_RE = re.compile(
    r"^(?:г\.?|город|пос\.?|пгт\.?|дер\.?|с\.?|посёлок|поселок|ст-ца\.?|"
    r"станица|х\.?|хутор|аул|рп\.?|гп\.?|деревня)\s+",
    re.IGNORECASE,
)

# Признаки «регионального» фрагмента (не из whitelist) — выбрасываем целиком
_REGION_JUNK_RE = re.compile(
    r"(?:автономный\s+округ|автономная\s+область|"
    r"\b(?:республика|область|край)\b|"
    r"ский\s+край|ской\s+край)",
    re.IGNORECASE,
)

# Улица, дом, корпус, квартира и т.п. (подстрока во фрагменте)
_ADDRESS_DETAIL_RE = re.compile(
    r"(?i)"
    r"\bул\.?\b|\bулиц[ае]?\b|\bпроспект\b|\bпросп\.?\b|\bпр-т\.?\b|"
    r"\bнаб\.?\b|\bнабережн\w*|\bпер\.?\b|\bпереулок\b|\bпл\.?\b|\bплощадь\b|"
    r"\bшоссе\b|\bш\.?\s*[0-9]|\bб-р\b|\bбул\.?\b|\bбульвар\b|"
    r"\bмкр\.?\b|\bмикрорайон\b|\bкв-л\b|\bаллея\b|\bал\.?\b|\bтупик\b|\bлиния\b|"
    r"д\.?\s*\d|дом\s*\d|дом\s+[0-9]|"
    r"кв\.?\s*\d|\bквартира\b|"
    r"оф\.?\s*\d|офис\s*\d|"
    r"стр\.?\s*\d|\bстроение\s*\d|"
    r"корп\.?\s*\d|лит\.?\s*[а-яa-z]?|"
    r"вл\.?\s*\d|\bвладение\s*\d|пом\.?\s*\d|"
    r"эт\.?\s*\d|этаж\s*\d|"
    r"\d+\s*[кк]\s*\d+"
)

_POSTAL_CODE_RE = re.compile(r"^\d{6}$")


def _collapse_spaces(s: str) -> str:
    return " ".join(s.split())


def _normalize_fragment_for_match(fragment: str) -> str:
    """Нормализация одного фрагмента адреса для поиска в whitelist."""
    t = fragment.strip()
    if not t:
        return ""
    t = _PREFIX_RE.sub("", t)
    t = t.strip()
    t = _collapse_spaces(t)
    return t.lower()


def _build_lookup() -> dict[str, str]:
    lookup: dict[str, str] = {}
    for canon in ALLOWED_LOCATIONS:
        key = _normalize_fragment_for_match(canon)
        if key:
            lookup[key] = canon
    for alias_key, canon in _EXTRA_ALIASES.items():
        nk = _collapse_spaces(alias_key.lower())
        lookup[nk] = canon
    return lookup


_LOOKUP: Final[dict[str, str]] = _build_lookup()


def _match_fragment(fragment: str) -> Optional[str]:
    key = _normalize_fragment_for_match(fragment)
    if not key:
        return None
    return _LOOKUP.get(key)


def _is_region_junk(fragment: str) -> bool:
    """Регион/республика/край без совпадения с whitelist (целиком)."""
    t = fragment.strip()
    if not t:
        return False
    if _match_fragment(t) is not None:
        return False
    return bool(_REGION_JUNK_RE.search(t))


def _is_address_detail(fragment: str) -> bool:
    """Похоже на улицу, дом, корпус и т.д. — сохраняем текст фрагмента."""
    t = fragment.strip()
    if not t or len(t) > 250:
        return False
    if _POSTAL_CODE_RE.match(t):
        return False
    return bool(_ADDRESS_DETAIL_RE.search(t))


def clean_address(address: str | None) -> Optional[str]:
    """
    Локации из белого списка (канон) + фрагменты улицы/дома и т.п.

    Фрагменты разделяются запятой. Регионы вне whitelist отбрасываются.
    Нужна хотя бы одна локация из списка, иначе None.

    Порядок — по первому вхождению; дубликаты городов и одинаковых деталей
    не повторяются.
    """
    if not address or not isinstance(address, str):
        return None

    address = address.strip()
    if not address:
        return None

    try:
        parts = [p.strip() for p in address.split(",")]
        seen_locations: set[str] = set()
        seen_detail_keys: set[str] = set()
        ordered: list[str] = []

        for part in parts:
            if not part:
                continue
            canon = _match_fragment(part)
            if canon:
                if canon not in seen_locations:
                    seen_locations.add(canon)
                    ordered.append(canon)
                continue
            if _is_region_junk(part):
                continue
            if _is_address_detail(part):
                detail_key = _collapse_spaces(part.lower())
                if detail_key not in seen_detail_keys:
                    seen_detail_keys.add(detail_key)
                    ordered.append(_collapse_spaces(part))
                continue

        if not seen_locations:
            logger.debug("Адрес без допустимых локаций: %r", address)
            return None

        result = ", ".join(ordered)
        logger.debug("Адрес: %r -> %r", address, result)
        return result
    except Exception as e:
        logger.error("Ошибка очистки адреса %r: %s", address, e, exc_info=True)
        return None
