import json
from types import SimpleNamespace

from anonimizar.ia.finder import RULES, Finder


def test_the_fixed_instructions_are_marked_for_caching():
    sent = {}

    def create(**kwargs):
        sent.update(kwargs)
        message = SimpleNamespace(content=json.dumps({"es_hoja_de_vida": False}))
        return SimpleNamespace(usage=None, choices=[SimpleNamespace(message=message)])

    finder = Finder.__new__(Finder)
    finder._model, finder._count = "m", lambda usage: None
    finder._client = SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=create)))
    assert finder.find("texto de la página") == (False, [], [])
    [rules] = sent["messages"][0]["content"]
    assert rules["text"] == RULES and rules["prompt_cache_breakpoint"] == {"mode": "explicit"}
    assert sent["extra_body"]["prompt_cache_options"]["mode"] == "explicit"
    assert sent["messages"][1]["content"] == "texto de la página"
