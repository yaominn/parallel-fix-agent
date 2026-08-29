"""Descriptive statistics."""

from collections import Counter


def mean(numbers):
    """Arithmetic mean."""
    return sum(numbers) / len(numbers)


def median(numbers)
    """Middle value; average of the middle two when the count is even."""
    ordered = sorted(numbers)
    midpoint = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / 2


def mode(numbers):
    """Most common value."""
    return Counter(numbers).most_common(1)[0][0]
