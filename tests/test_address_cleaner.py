"""
Тесты для utils.address_cleaner.

Проверяют whitelist локаций и сохранение улицы/дома.
"""

import pytest
from utils.address_cleaner import clean_address


class TestCleanAddress:
    """Тесты функции clean_address()."""

    def test_republic_and_city_keeps_street(self):
        """Республика + город из списка + улица."""
        result = clean_address("Республика Татарстан, г. Казань, ул. Баумана")
        assert result == "Казань, ул. Баумана"

    def test_moscow_oblast_podolsk_keeps_mo_and_street(self):
        """Московская область + не из списка город + улица."""
        result = clean_address("Московская область, г. Подольск, ул. Ленина")
        assert result == "МО, ул. Ленина"

    def test_mo_alias(self):
        """Сокращение МО в адресе."""
        assert clean_address("МО, г. Химки") == "МО"

    def test_len_obl_alias_with_street(self):
        """Ленинградская область → Лен. Обл. + улица."""
        r = clean_address("Ленинградская область, г. Гатчина, ул. Советская")
        assert r == "Лен. Обл., ул. Советская"

    def test_len_obl_canonical(self):
        assert clean_address("Лен. Обл., Санкт-Петербург") == "Лен. Обл., Санкт-Петербург"

    def test_krasnodar_krai_with_street(self):
        """Край + город из whitelist + улица."""
        result = clean_address("Краснодарский край, г. Краснодар, ул. Красная")
        assert result == "Краснодар, ул. Красная"

    def test_moscow_street(self):
        result = clean_address("Москва, ул. Примерная")
        assert result == "Москва, ул. Примерная"

    def test_unknown_city_returns_none(self):
        """Город не из списка — None (даже с улицей)."""
        assert clean_address("Тверская область, г. Тверь, ул. Ленина") is None

    def test_none_input(self):
        assert clean_address(None) is None

    def test_empty_string(self):
        assert clean_address("") is None
        assert clean_address("   ") is None

    def test_non_string_input(self):
        assert clean_address(123) is None

    def test_no_whitelist_fragment(self):
        assert clean_address("ул. Тверская, д. 1") is None

    def test_dedupe_same_city_and_street(self):
        assert clean_address("Москва, Москва, ул. Ленина") == "Москва, ул. Ленина"

    def test_spb_alias_with_prospekt(self):
        assert clean_address("СПб, Невский проспект") == "Санкт-Петербург, Невский проспект"

    def test_case_insensitive(self):
        r = clean_address("МОСКОВСКАЯ ОБЛАСТЬ, г. Химки")
        assert r == "МО"

    def test_house_fragment(self):
        """Отдельный фрагмент «д. 5» после города."""
        r = clean_address("Уфа, ул. Ленина, д. 5")
        assert r == "Уфа, ул. Ленина, д. 5"
