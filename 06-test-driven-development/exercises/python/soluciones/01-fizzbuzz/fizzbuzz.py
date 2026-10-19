"""FizzBuzz kata, built one rule at a time with TDD."""


def fizzbuzz(n):
    """Return the FizzBuzz word for n."""
    if n % 3 == 0:
        return "Fizz"
    if n % 5 == 0:
        return "Buzz"
    return None
