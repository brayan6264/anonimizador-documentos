import re
import unicodedata


def plain(value):
    text = unicodedata.normalize("NFKD", str(value).lower())
    text = text.encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[_.\-]", " ", text).split())


def squash(value):
    return re.sub(r"[^a-z0-9]", "", plain(value))
