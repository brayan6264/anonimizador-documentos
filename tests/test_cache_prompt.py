import json
from types import SimpleNamespace

import fitz

from anonimizar.ia.finder import RULES
from anonimizar.ia.vista import PROMPT, look

# 1.024 tokens es lo mínimo que OpenAI guarda en caché; en español son unas 4 letras por token.
ENOUGH = 4600


def test_instructions_are_long_enough_to_be_cached():
    assert len(RULES) >= ENOUGH and len(PROMPT) >= ENOUGH


def test_the_image_request_marks_the_instructions_for_the_cache():
    sent = []

    def create(**kwargs):
        sent.append(kwargs)
        content = json.dumps({"es_hoja_de_vida": False, "datos": []})
        return SimpleNamespace(usage=None, choices=[
            SimpleNamespace(message=SimpleNamespace(content=content))])

    ai = SimpleNamespace(_model="m", _count=lambda usage: None, _client=SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    look(ai, fitz.open().new_page(width=100, height=90))
    system = sent[0]["messages"][0]["content"]
    assert system[0]["text"] == PROMPT and system[0]["prompt_cache_breakpoint"]
