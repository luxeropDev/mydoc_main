import re
from typing import Optional


def normalize_phone_digits(phone: str) -> str:
    digits = re.sub(r"\D+", "", phone or "")
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    return digits


def mask_iin(iin: Optional[str]) -> Optional[str]:
    if not iin:
        return None
    clean = re.sub(r"\D+", "", iin)
    if len(clean) >= 6:
        return f"{clean[:6]}******"
    return "******"


def mask_phone(phone: Optional[str]) -> Optional[str]:
    if not phone:
        return None
    digits = normalize_phone_digits(phone)
    if len(digits) >= 11:
        return f"+{digits[0]} ({digits[1:4]}) ***-**-{digits[-2:]}"
    return phone


def is_valid_iin(iin: str) -> bool:
    return bool(re.fullmatch(r"\d{12}", (iin or "").strip()))


def is_valid_dob_ddmmyyyy(dob: str) -> bool:
    if not re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", (dob or "").strip()):
        return False
    day_s, month_s, year_s = dob.split(".")
    day, month, year = int(day_s), int(month_s), int(year_s)
    return 1 <= day <= 31 and 1 <= month <= 12 and 1900 <= year <= 2100
