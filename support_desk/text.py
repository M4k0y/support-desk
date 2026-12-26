"""Small, dependency free English text processing."""
import re

STOPWORDS = set("""a about after all am an and any are as at be been but by can could did do does
for from had has have how i if in into is it its just me my no not of on once one or our out please
so some than that the their them then there these they this to today too until up us was we were
what when where which who will with would you your hello hi thanks thank want need know tell get
""".split())


def stem(word):
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            word = word[: -len(suffix)]
            break
    return word[:-1] if word.endswith("e") and len(word) > 3 else word


def tokens(text, normalize=True):
    words = re.findall(r"[a-z0-9]+", text.lower())
    if not normalize:
        return words
    return [stem(w) for w in words if w not in STOPWORDS]


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
