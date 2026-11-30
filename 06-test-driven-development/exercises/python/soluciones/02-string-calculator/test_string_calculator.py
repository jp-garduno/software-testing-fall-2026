"""Tests for the String Calculator kata, written one requirement at a time (TDD)."""

# Tests are grouped by requirement, and some requirements need a single case.
# pylint: disable=too-few-public-methods

import pytest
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


class TestRequirement4UnknownAmount:
    """Requirement 4: any amount of comma-separated numbers is added."""

    def test_three_numbers(self):
        """One more than a pair."""
        assert add("1,2,3") == 6

    def test_five_numbers(self):
        """A longer list."""
        assert add("1,2,3,4,5") == 15


class TestRequirement5NewlineDelimiter:
    """Requirement 5: a newline also separates numbers."""

    def test_newline_mixed_with_comma(self):
        """Newline and comma in the same input."""
        assert add("1\n2,3") == 6

    def test_only_newlines(self):
        """Newline alone as the separator."""
        assert add("1\n2\n3") == 6


class TestRequirement6CustomDelimiter:
    """Requirement 6: "//[delimiter]\\n[numbers]" sets a custom delimiter."""

    def test_semicolon(self):
        """The example from the kata."""
        assert add("//;\n1;2") == 3

    def test_pipe(self):
        """A delimiter that is special in regular expressions."""
        assert add("//|\n1|2|3") == 6

    def test_asterisk(self):
        """Another regex metacharacter."""
        assert add("//*\n1*2*3") == 6


class TestRequirement7Negatives:
    """Requirement 7: negative numbers raise an exception that lists them."""

    def test_single_negative_is_reported(self):
        """One negative among positives."""
        with pytest.raises(ValueError, match="^negatives not allowed: -1$"):
            add("-1,2")

    def test_all_negatives_are_reported(self):
        """Every negative is listed, in order, not just the first one."""
        with pytest.raises(ValueError, match="^negatives not allowed: -2, -3$"):
            add("1,-2,-3")


class TestRequirement8IgnoreAboveThousand:
    """Requirement 8: numbers greater than 1000 are ignored."""

    def test_1001_is_ignored(self):
        """Just above the limit."""
        assert add("2,1001") == 2

    def test_1000_is_still_added(self):
        """The limit itself counts; only numbers above it are dropped."""
        assert add("1000,1001,2") == 1002


class TestRequirement9LongDelimiter:
    """Requirement 9: a delimiter in brackets can be any length."""

    def test_three_asterisks(self):
        """A multi-character delimiter made of regex metacharacters."""
        assert add("//[***]\n1***2***3") == 6

    def test_three_dashes(self):
        """A multi-character delimiter that looks like minus signs."""
        assert add("//[---]\n1---2---3") == 6


class TestRequirement10MultipleDelimiters:
    """Requirement 10: several bracketed delimiters can be declared."""

    def test_two_single_character_delimiters(self):
        """One-character delimiters."""
        assert add("//[*][%]\n1*2%3") == 6

    def test_two_long_delimiters(self):
        """Multi-character delimiters."""
        assert add("//[**][%%]\n1**2%%3") == 6

    def test_delimiter_that_contains_another(self):
        """The longer "**" must win over "*", or "1**2" splits into "1", "", "2"."""
        assert add("//[*][**]\n1**2*3") == 6
