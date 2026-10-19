"""String Calculator kata, built one requirement at a time with TDD."""


def add(numbers):
    """Return the sum of the numbers in the string."""
    if numbers == "":
        return 0
    if "," in numbers:
        first, second = numbers.split(",")
        return int(first) + int(second)
    return int(numbers)
