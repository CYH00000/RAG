from openai import OpenAI


class DeepSeekLLM:
    def __init__(self, api_key: str, model: str = "deepseek-v4-pro"):
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
        )
        self.model = model

    def generate(self, system_prompt: str, user_message: str,
                 temperature: float = 0.3, max_tokens: int = 1500) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
