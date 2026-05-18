"""
Тесты для дедупликации по названию и адресу.

Проверяют корректность функции remove_duplicates_by_name_address
и комбинированной дедупликации.
"""

import pandas as pd
import pytest
from modules.data_processor import (
    remove_duplicates_by_name_address,
    remove_duplicates,
)


class TestRemoveDuplicatesByNameAddress:
    """Тесты функции remove_duplicates_by_name_address()."""

    def test_remove_exact_duplicates(self):
        """Удаление точных дубликатов по названию+адресу."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А", "Компания Б"],
            "Адрес": ["ул. Ленина, 1", "ул. Ленина, 1", "ул. Мира, 2"],
            "Рабочий телефон": ["79001234567", "79001234568", "79001234569"],
        })

        result, count = remove_duplicates_by_name_address(df)

        assert len(result) == 2
        assert count == 1

    def test_no_duplicates(self):
        """Нет дубликатов — DataFrame не изменяется."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания Б"],
            "Адрес": ["ул. Ленина, 1", "ул. Мира, 2"],
        })

        result, count = remove_duplicates_by_name_address(df)

        assert len(result) == 2
        assert count == 0

    def test_different_address_same_name(self):
        """Одинаковое название, разные адреса — не дубликаты."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А"],
            "Адрес": ["ул. Ленина, 1", "ул. Мира, 2"],
        })

        result, count = remove_duplicates_by_name_address(df)

        assert len(result) == 2
        assert count == 0

    def test_same_address_different_name(self):
        """Одинаковый адрес, разные названия — не дубликаты."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания Б"],
            "Адрес": ["ул. Ленина, 1", "ул. Ленина, 1"],
        })

        result, count = remove_duplicates_by_name_address(df)

        assert len(result) == 2
        assert count == 0

    def test_missing_columns(self):
        """Отсутствующие колонки — ValueError."""
        df = pd.DataFrame({"Рабочий телефон": ["79001234567"]})

        with pytest.raises(ValueError, match="Отсутствуют колонки"):
            remove_duplicates_by_name_address(df)

    def test_empty_dataframe(self):
        """Пустой DataFrame."""
        df = pd.DataFrame(columns=["Название компании", "Адрес"])

        result, count = remove_duplicates_by_name_address(df)

        assert len(result) == 0
        assert count == 0

    def test_nan_values(self):
        """Обработка NaN значений."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", None, "Компания А"],
            "Адрес": ["ул. Ленина, 1", "ул. Мира, 2", None],
        })

        result, count = remove_duplicates_by_name_address(df)

        # None преобразуется в "None", дубликатов нет
        assert count == 0


class TestRemoveDuplicatesCombined:
    """Тесты комбинированной дедупликации."""

    def test_both_types(self):
        """Дедупликация по телефонам И по названию+адресу."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А", "Компания Б"],
            "Адрес": ["ул. Ленина, 1", "ул. Мира, 2", "ул. Ленина, 1"],
            "phone_1": ["79001234567", "79001234567", "79001234567"],
            "phone_2": ["", "", ""],
        })

        result, stats = remove_duplicates(df)

        # Все три записи — дубликаты (по телефонам или по названию+адресу)
        assert stats["by_phone"] > 0 or stats["by_name_address"] > 0
        assert len(result) <= 2

    def test_phone_only_mode(self):
        """Только дедупликация по телефонам."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А"],
            "Адрес": ["ул. Ленина, 1", "ул. Мира, 2"],
            "phone_1": ["79001234567", "79001234567"],
            "phone_2": ["", ""],
        })

        result, stats = remove_duplicates(df, remove_by_name_address=False)

        assert stats["by_phone"] == 1
        assert stats["by_name_address"] == 0

    def test_name_address_only_mode(self):
        """Только дедупликация по названию+адресу."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А"],
            "Адрес": ["ул. Ленина, 1", "ул. Ленина, 1"],
            "phone_1": ["79001234567", "79001234568"],
            "phone_2": ["", ""],
        })

        result, stats = remove_duplicates(df, remove_by_phone=False)

        assert stats["by_phone"] == 0
        assert stats["by_name_address"] == 1

    def test_no_duplicates_flag(self):
        """Флаг remove_duplicates_flag=False — ничего не удаляется."""
        df = pd.DataFrame({
            "Название компании": ["Компания А", "Компания А"],
            "Адрес": ["ул. Ленина, 1", "ул. Ленина, 1"],
            "phone_1": ["79001234567", "79001234567"],
            "phone_2": ["", ""],
        })

        result, stats = remove_duplicates(df, remove_duplicates_flag=False)

        assert len(result) == 2
        assert stats["total"] == 0
