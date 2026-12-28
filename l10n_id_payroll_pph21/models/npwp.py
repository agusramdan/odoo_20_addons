import re


def normalize_npwp(value):
    value = (value or "").strip()
    if not re.fullmatch(r"[0-9.\-\s]+", value):
        return False

    digits = re.sub(r"\D", "", value)
    if len(digits) == 15:
        return f"0{digits}"
    if len(digits) == 16:
        return digits
    return False
