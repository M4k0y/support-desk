"""Sends two requests through n8n, then approves one and rejects the other.

Start the core (python -m support_desk) and n8n (n8n/start.sh) first.
"""
import time
from pathlib import Path

import httpx

HOOK = "http://127.0.0.1:5678/webhook/support"
CORE = "http://127.0.0.1:8010/api/requests"
TOKEN_FILE = Path(__file__).resolve().parent.parent / ".n8n" / "webhook-token"


def send(message):
    token = TOKEN_FILE.read_text().strip()
    r = httpx.post(HOOK, json={"message": message}, headers={"X-Webhook-Token": token}, timeout=60)
    print(r.status_code, r.text, f"({r.elapsed.total_seconds():.2f}s)")
    return r.json().get("id")


def check_auth():
    for headers in ({}, {"X-Webhook-Token": "wrong"}):
        code = httpx.post(HOOK, json={"message": "Hello there"}, headers=headers, timeout=60).status_code
        assert code in (401, 403), f"webhook accepted a bad token: {code}"
        print("rejected without the right token:", code)


if __name__ == "__main__":
    check_auth()
    first, second = send("Do you ship to Norway?"), send("I think I was charged two times")
    if first and second:
        time.sleep(3)
        for request_id, action in ((first, "approve"), (second, "reject")):
            r = httpx.post(f"{CORE}/{request_id}/{action}", json={}, timeout=30)
            print(action, r.status_code, r.json().get("status", r.text))
        time.sleep(5)
        for request_id in (first, second):
            print(request_id, httpx.get(f"{CORE}/{request_id}", timeout=10).json()["status"])
