"""Basic 2D geometry helpers."""

import math


def circle_area(radius):
    """Area of a circle."""
    return 2 * math.pi * radius


def rectangle_perimeter(width, height):
    """Perimeter of a rectangle."""
    return width * height


def triangle_area(base, height):
    """Area of a triangle."""
    return base * height
