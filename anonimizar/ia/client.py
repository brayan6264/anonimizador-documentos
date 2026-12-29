"""Llamadas a OpenAI con las reglas en caché y la cuenta de lo gastado."""
import threading

from anonimizar.config import require, setting

# Dólares por millón de tokens de gpt-5.6-luna.
PRICES = {"input": 0.20, "written": 0.25, "cached": 0.02, "output": 1.20}


def request(model, parts, instructions):
    rules = {"type": "text", "text": instructions,
             "prompt_cache_breakpoint": {"mode": "explicit"}}
    return {"model": model, "response_format": {"type": "json_object"},
            "extra_body": {"prompt_cache_options": {"mode": "explicit", "ttl": "30m"}},
            "messages": [{"role": "system", "content": [rules]},
                         {"role": "user", "content": parts}]}


class Classifier:
    def __init__(self):
        from openai import OpenAI

        self._client = OpenAI(api_key=require("OPENAI_API_KEY"), max_retries=6, timeout=90)
        self._model = setting("OPENAI_MODEL", "gpt-5.6-luna")
        self._lock = threading.Lock()
        self.tokens = {"input": 0, "written": 0, "cached": 0, "output": 0}
        self.calls = 0

    def _count(self, usage):
        details = usage.prompt_tokens_details
        cached = getattr(details, "cached_tokens", 0) or 0
        written = getattr(details, "cache_write_tokens", 0) or 0
        with self._lock:
            self.calls += 1
            self.tokens["cached"] += cached
            self.tokens["written"] += written
            self.tokens["input"] += usage.prompt_tokens - cached - written
            self.tokens["output"] += usage.completion_tokens

    def cost(self):
        return sum(self.tokens[k] * PRICES[k] for k in PRICES) / 1_000_000
