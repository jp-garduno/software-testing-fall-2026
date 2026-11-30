"""String Calculator kata, built one requirement at a time with TDD."""

import re


def add(numbers):
    """Return the sum of the numbers in the string."""
    if numbers == "":
        return 0
    if numbers.startswith("//"):
        header, numbers = numbers[2:].split("\n", 1)
        delimiters = re.findall(r"\[([^\]]+)\]", header) or [header]
        # Longest first, so "**" is replaced before "*" can break it apart.
        for delimiter in sorted(delimiters, key=len, reverse=True):
            numbers = numbers.replace(delimiter, ",")
    numbers = numbers.replace("\n", ",")
    values = [int(part) for part in numbers.split(",")]
    negatives = [value for value in values if value < 0]
    if negatives:
        raise ValueError(
            "negatives not allowed: " + ", ".join(str(value) for value in negatives)
        )
    return sum(value for value in values if value <= 1000)
