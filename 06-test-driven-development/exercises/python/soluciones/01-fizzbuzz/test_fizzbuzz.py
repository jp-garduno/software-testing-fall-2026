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


class TestRule2Buzz:
    """Rule 2: if the number is divisible by 5, return "Buzz"."""

    def test_returns_buzz_for_five(self):
        """5 is the smallest multiple of 5."""
        assert fizzbuzz(5) == "Buzz"

    def test_returns_buzz_for_ten(self):
        """10 is another multiple of 5."""
        assert fizzbuzz(10) == "Buzz"

    def test_returns_buzz_for_one_hundred(self):
        """100 is the largest multiple of 5 in the 1-100 range."""
        assert fizzbuzz(100) == "Buzz"
