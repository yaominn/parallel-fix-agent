"""Test suite. The tests define correct behaviour; do not edit them to pass."""

import importlib

import pytest

import geometry
import inventory
import text_utils


def load_stats():
    """Import stats lazily.

    stats.py currently fails to import, and a module-level import would abort
    collection for the whole suite rather than failing just these tests.
    """
    return importlib.import_module("stats")


class TestGeometry:
    def test_circle_area(self):
        assert geometry.circle_area(2) == pytest.approx(12.566370614)

    def test_circle_area_unit(self):
        assert geometry.circle_area(1) == pytest.approx(3.14159265)

    def test_rectangle_perimeter(self):
        assert geometry.rectangle_perimeter(3, 4) == 14

    def test_rectangle_perimeter_square(self):
        assert geometry.rectangle_perimeter(5, 5) == 20

    def test_triangle_area(self):
        assert geometry.triangle_area(6, 4) == 12.0


class TestTextUtils:
    def test_word_count(self):
        assert text_utils.word_count("hello world foo") == 3

    def test_word_count_single(self):
        assert text_utils.word_count("solo") == 1

    def test_reverse_words(self):
        assert text_utils.reverse_words("a b c") == "c b a"

    def test_reverse_words_sentence(self):
        assert text_utils.reverse_words("the quick brown fox") == "fox brown quick the"

    def test_is_palindrome(self):
        assert text_utils.is_palindrome("A man a plan a canal Panama") is True

    def test_is_not_palindrome(self):
        assert text_utils.is_palindrome("hello world") is False


class TestStats:
    def test_mean(self):
        assert load_stats().mean([1, 2, 3, 4]) == 2.5

    def test_median_odd(self):
        assert load_stats().median([3, 1, 2]) == 2

    def test_median_even(self):
        assert load_stats().median([4, 1, 3, 2]) == 2.5

    def test_mode(self):
        assert load_stats().mode([1, 2, 2, 3]) == 2


class TestInventory:
    def test_total_value(self):
        inv = inventory.Inventory()
        inv.add_item("apple", 3, 1.50)
        inv.add_item("pear", 2, 2.00)
        assert inv.total_value() == pytest.approx(8.50)

    def test_item_count(self):
        inv = inventory.Inventory()
        inv.add_item("apple", 3, 1.50)
        inv.add_item("pear", 2, 2.00)
        assert inv.item_count() == 2

    def test_remove_item_reduces_quantity(self):
        inv = inventory.Inventory()
        inv.add_item("apple", 5, 1.00)
        inv.remove_item("apple", 2)
        assert inv.items["apple"]["quantity"] == 3

    def test_remove_item_drops_empty_entry(self):
        inv = inventory.Inventory()
        inv.add_item("apple", 2, 1.00)
        inv.remove_item("apple", 2)
        assert inv.item_count() == 0

    def test_remove_unknown_item_raises(self):
        with pytest.raises(KeyError):
            inventory.Inventory().remove_item("ghost", 1)

    def test_remove_too_many_raises(self):
        inv = inventory.Inventory()
        inv.add_item("apple", 1, 1.00)
        with pytest.raises(ValueError):
            inv.remove_item("apple", 5)
