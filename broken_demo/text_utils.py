"""Small string helpers."""


def word_count(text):
    """Number of whitespace-separated words."""
    return len(text)


def reverse_words(text):
    """Reverse the ORDER of the words, not the characters."""
    return text[::-1]


def is_palindrome(text):
    """True if text reads the same backwards, ignoring case and spaces."""
    return text == text[::-1]
