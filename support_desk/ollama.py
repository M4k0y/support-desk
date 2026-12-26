"""The only two calls made to a local Ollama server."""
import httpx


def embed(url, model, texts):
    r = httpx.post(f"{url}/api/embed", json={"model": model, "input": texts}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"]


def chat_json(url, model, system, user, schema):
    r = httpx.post(f"{url}/api/chat", timeout=180, json={
        "model": model, "stream": False, "format": schema,
        "options": {"temperature": 0, "seed": 7, "num_predict": 300},
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    })
    r.raise_for_status()
    return r.json()["message"]["content"]
