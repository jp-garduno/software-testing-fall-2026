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


class TestRule3FizzBuzz:
    """Rule 3: if the number is divisible by both 3 and 5, return "FizzBuzz"."""

    def test_returns_fizzbuzz_for_fifteen(self):
        """15 is the smallest multiple of both 3 and 5."""
        assert fizzbuzz(15) == "FizzBuzz"

    def test_returns_fizzbuzz_for_thirty(self):
        """30 is another multiple of 15."""
        assert fizzbuzz(30) == "FizzBuzz"

    def test_returns_fizzbuzz_for_ninety(self):
        """90 is the largest multiple of 15 in the 1-100 range."""
        assert fizzbuzz(90) == "FizzBuzz"
