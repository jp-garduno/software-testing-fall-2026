"""String Calculator kata, built one requirement at a time with TDD."""


def add(numbers):
    """Return the sum of the numbers in the string."""
    if numbers == "":
        return 0
    if numbers.startswith("//"):
        delimiter, numbers = numbers[2:].split("\n", 1)
        numbers = numbers.replace(delimiter, ",")
    numbers = numbers.replace("\n", ",")
    return sum(int(part) for part in numbers.split(","))
