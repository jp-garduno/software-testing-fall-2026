"""Tests for the FizzBuzz kata, written one rule at a time (TDD)."""

from fizzbuzz import fizzbuzz


class TestRule1Fizz:
    """Rule 1: if the number is divisible by 3, return "Fizz"."""

    def test_returns_fizz_for_three(self):
        """3 is the smallest multiple of 3."""
        assert fizzbuzz(3) == "Fizz"

    def test_returns_fizz_for_six(self):
        """6 is another multiple of 3."""
        assert fizzbuzz(6) == "Fizz"

    def test_returns_fizz_for_ninety_nine(self):
        """99 is the largest multiple of 3 in the 1-100 range."""
        assert fizzbuzz(99) == "Fizz"
