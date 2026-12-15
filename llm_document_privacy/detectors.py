"""Span detectors for common Chilean and payment identifiers."""
import re

# Require digit boundaries so embedded fragments in longer numbers are ignored.
_RUT = re.compile(r"(?<![\w])([0-9]{1,2}(?:\.[0-9]{3}){2}|[0-9]{7,8})[ \t]*-[ \t]*([0-9Kk])(?![\w])")
_COMPACT_RUT = re.compile(r"(?<!\w)([0-9]{7,8})([0-9Kk])(?!\w)")
_CHILE = (
    r"(?:(?:[29]|\([29]\))[ .-]?\d{4}[ .-]?\d{4}"
    r"|(?:[3-7][1-9]|\([3-7][1-9]\))[ .-]?\d{3}[ .-]?\d{4})"
)
_PHONE = re.compile(
    r"(?<!\w)(?:"
    rf"(?:(?:\+?56|\(\+?56\))[ .-]?)?{_CHILE}"
    r"|\+[1-9](?:[ .()-]{0,3}\d){7,14}"
    r")(?!\w)"
)
# Try each possible start, even when a preceding reference number is present.
_CARD = re.compile(r"(?<!\w)(?=((?:\d[ -]?){12,18}\d)(?!\w))")


def _rut_valid(match):
    digits = match.group(1).replace(".", "")
    total = sum(int(d) * (2 + i % 6) for i, d in enumerate(reversed(digits)))
    remainder = 11 - total % 11
    check = "0" if remainder == 11 else "K" if remainder == 10 else str(remainder)
    return check == match.group(2).upper()


def rut_spans(text):
    """Yield valid Chilean RUT spans, accepting dotted or plain body."""
    for match in _RUT.finditer(text):
        if _rut_valid(match):
            yield match.span()


def compact_rut_spans(text):
    """Opt-in compact RUT check for numeric columns without punctuation."""
    for match in _COMPACT_RUT.finditer(text):
        if _rut_valid(match):
            yield match.span()


def phone_spans(text):
    """Yield Chilean 9-digit mobile/landline or +country-code phone spans."""
    for match in _PHONE.finditer(text):
        yield match.span()


def _luhn(value):
    digits = [int(ch) for ch in value if ch.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def card_spans(text):
    """Yield 13–19 digit Luhn-valid card number spans."""
    for match in _CARD.finditer(text):
        value = match.group(1)
        # A following number may have been included in the longest match.
        for end in range(len(value), 12, -1):
            if end < len(value) and value[end] not in " -":
                continue
            if _luhn(value[:end]):
                yield match.start(), match.start() + end
                break
