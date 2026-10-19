"""Tests for the String Calculator kata, written one requirement at a time (TDD)."""

# Tests are grouped by requirement, and some requirements need a single case.
# pylint: disable=too-few-public-methods

from string_calculator import add


class TestRequirement1EmptyString:
    """Requirement 1: an empty string returns 0."""

    def test_empty_string_returns_zero(self):
        """Nothing to add means a sum of 0."""
        assert add("") == 0


class TestRequirement2SingleNumber:
    """Requirement 2: a single number returns that number."""

    def test_one_returns_one(self):
        """The smallest positive number."""
        assert add("1") == 1

    def test_five_returns_five(self):
        """Another single digit."""
        assert add("5") == 5

    def test_multi_digit_number(self):
        """A number with more than one digit is still one number."""
        assert add("42") == 42


class TestRequirement3TwoNumbers:
    """Requirement 3: two numbers separated by a comma are added."""

    def test_one_and_two(self):
        """The smallest pair."""
        assert add("1,2") == 3

    def test_five_and_ten(self):
        """A pair with a two-digit number."""
        assert add("5,10") == 15
