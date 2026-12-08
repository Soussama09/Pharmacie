import re


def normalize_phone(value):
    digits = re.sub(r'\D+', '', value or '')
    if digits.startswith('00212'):
        digits = '0' + digits[5:]
    elif digits.startswith('212') and len(digits) > 9:
        digits = '0' + digits[3:]
    return digits
