"""String Calculator kata, built one requirement at a time with TDD."""


def add(numbers):
    """Return the sum of the numbers in the string."""
    if numbers == "":
        return 0
    numbers = numbers.replace("\n", ",")
    return sum(int(part) for part in numbers.split(","))
