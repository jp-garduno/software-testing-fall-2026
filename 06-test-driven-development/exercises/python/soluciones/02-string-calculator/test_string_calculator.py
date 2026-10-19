"""Tests for the String Calculator kata, written one requirement at a time (TDD)."""

# Tests are grouped by requirement, and some requirements need a single case.
# pylint: disable=too-few-public-methods

from string_calculator import add


class TestRequirement1EmptyString:
    """Requirement 1: an empty string returns 0."""

    def test_empty_string_returns_zero(self):
        """Nothing to add means a sum of 0."""
        assert add("") == 0
