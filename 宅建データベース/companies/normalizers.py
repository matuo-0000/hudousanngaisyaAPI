import re
import unicodedata


def normalize_license_number(value):
    text = unicodedata.normalize("NFKC", str(value or ""))
    text = re.sub(r"[（(][^）)]*[）)]", "", text)
    text = re.sub(r"[第号\s]", "", text)
    return text
