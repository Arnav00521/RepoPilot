from types import SimpleNamespace

from repopilot.llm.groq_llm import GroqLLM


class FakeGroqClient:
    """Looks like the Groq client, but never uses the internet."""

    def __init__(self, reply_text):
        self.reply_text = reply_text
        self.calls = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.reply_text)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_complete_returns_the_reply_text():
    llm = GroqLLM(client=FakeGroqClient("hello there"))

    assert llm.complete("say hello") == "hello there"


def test_prompt_is_sent_as_a_user_message():
    client = FakeGroqClient("ok")
    llm = GroqLLM(client=client)

    llm.complete("find the bug")

    assert len(client.calls) == 1
    assert client.calls[0]["messages"] == [{"role": "user", "content": "find the bug"}]


def test_default_model_is_used():
    client = FakeGroqClient("ok")
    llm = GroqLLM(client=client)

    llm.complete("x")

    assert client.calls[0]["model"] == "openai/gpt-oss-120b"


def test_custom_model_is_used():
    client = FakeGroqClient("ok")
    llm = GroqLLM(model="openai/gpt-oss-20b", client=client)

    llm.complete("x")

    assert client.calls[0]["model"] == "openai/gpt-oss-20b"
