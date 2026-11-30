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


class TestRule4Number:
    """Rule 4: otherwise, return the number as a string."""

    def test_returns_one_as_string(self):
        """1 is the first number in the range."""
        assert fizzbuzz(1) == "1"

    def test_returns_two_as_string(self):
        """2 is not a multiple of 3 or 5."""
        assert fizzbuzz(2) == "2"

    def test_returns_ninety_eight_as_string(self):
        """98 is the largest non-multiple in the 1-100 range."""
        assert fizzbuzz(98) == "98"

    def test_returns_a_string_not_an_int(self):
        """The result is the text "7", not the integer 7."""
        assert isinstance(fizzbuzz(7), str)
