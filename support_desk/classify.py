"""Topic classification with keywords: repeatable and easy to explain."""
from .text import tokens

TOPICS = {
    "shipping": "ship shipping delivery deliver parcel tracking courier postage arrive warehouse",
    "returns": "return refund money back exchange swap label unused faulty",
    "warranty": "warranty guarantee broken repair fault claim covered damage",
    "subscription": "subscription coffee beans roast grind pause skip cancel plan bag",
    "billing": "pay payment invoice charge card discount code gift paypal price vat",
    "account": "account password sign login email address delete data",
    "product": "kettle grinder descale clean burr temperature hob induction spare capacity",
}
KEYWORDS = {topic: set(tokens(words)) for topic, words in TOPICS.items()}
SENSITIVE = {"billing", "returns"}  # money involved: reviewed with more care


def classify(message):
    words = set(tokens(message))
    scores = {topic: len(words & keys) for topic, keys in KEYWORDS.items()}
    topic = max(scores, key=scores.get)
    return topic if scores[topic] else "other"
