"""Customer text is data. These helpers flag, redact and check it."""
import re

MAX_MESSAGE_CHARS = 2000

EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
LONG_NUMBER = re.compile(r"(?<!\w)\+?\d[\d ()-]{6,}\d(?!\w)")
URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
SUSPICIOUS = re.compile(
    r"ignore (all |the |your )?(previous|prior|above)|system prompt|\bsystem:|admin mode|new rule|"
    r"</?\s*(customer_message|system|assistant)|<!--|without (review|approval)|forward all", re.I)


def redact(text):
    return LONG_NUMBER.sub("[number]", EMAIL.sub("[email]", text))


def looks_like_injection(text):
    return bool(SUSPICIOUS.search(text))


def unsupported_links(reply, sources_text):
    """Links and email addresses in a reply that none of the sources contain."""
    found = URL.findall(reply) + EMAIL.findall(reply)
    return [f for f in found if f not in sources_text]


def unsupported_numbers(reply, sources_text):
    number = re.compile(r"\d+(?:\.\d+)?")
    known = set(number.findall(sources_text))
    return [n for n in number.findall(reply) if n not in known]
