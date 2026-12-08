import os

from groq import Groq


class GroqLLM:
    """Sends a prompt to Groq and returns the reply text."""

    def __init__(self, model="openai/gpt-oss-120b", client=None):
        self.model = model
        self.client = client or Groq(api_key=os.environ.get("GROQ_API_KEY"))

    def complete(self, prompt):
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content