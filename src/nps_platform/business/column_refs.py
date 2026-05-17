from __future__ import annotations


def column_letter_to_index(letter: str) -> int:
    normalized = letter.strip().upper()
    if not normalized or not normalized.isalpha():
        raise ValueError(f"Invalid Excel column letter: {letter!r}")

    index = 0
    for char in normalized:
        index = index * 26 + ord(char) - 64
    return index - 1


def column_index_to_letter(index: int) -> str:
    if index < 0:
        raise ValueError(f"Excel column index must be non-negative: {index}")

    value = index + 1
    letters = ""
    while value:
        value, remainder = divmod(value - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters
