import concurrent.futures
from openai import OpenAI
from typing import List
import requests


class EmbeddingProvider:
    PROVIDERS = {
        "qwen": {
            "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "default_model": "text-embedding-v3",
            "mode": "openai",
        },
        "volcengine": {
            "base_url": "https://ark.cn-beijing.volces.com/api/v3",
            "default_model": "doubao-embedding-vision-250615",
            "mode": "volcengine_multimodal",
        },
    }

    def __init__(self, provider: str, api_key: str, model: str = None):
        if provider not in self.PROVIDERS:
            raise ValueError(f"Unknown provider: {provider}. Available: {list(self.PROVIDERS.keys())}")
        self.config = self.PROVIDERS[provider]
        self.api_key = api_key
        self.model = model or self.config["default_model"]
        if self.config["mode"] == "openai":
            self.client = OpenAI(api_key=api_key, base_url=self.config["base_url"])

    def embed(self, texts: List[str]) -> List[List[float]]:
        if isinstance(texts, str):
            texts = [texts]
        if self.config["mode"] == "openai":
            return self._embed_openai(texts)
        elif self.config["mode"] == "volcengine_multimodal":
            return self._embed_volcengine_multimodal(texts)
        else:
            raise ValueError(f"Unknown mode: {self.config['mode']}")

    def embed_single(self, text: str) -> List[float]:
        return self.embed(text)[0]

    def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        response = self.client.embeddings.create(
            model=self.model,
            input=texts,
        )
        embeddings = sorted(response.data, key=lambda x: x.index)
        return [e.embedding for e in embeddings]

    def _embed_volcengine_multimodal(self, texts: List[str]) -> List[List[float]]:
        url = f"{self.config['base_url']}/embeddings/multimodal"

        def _call_one(text: str) -> List[float]:
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            }
            payload = {
                "model": self.model,
                "encoding_format": "float",
                "input": [{"type": "text", "text": text}],
            }
            r = requests.post(url, json=payload, headers=headers, timeout=60)
            if r.status_code != 200:
                raise RuntimeError(f"Volcengine embedding failed ({r.status_code}): {r.text}")
            return r.json()["data"]["embedding"]

        if len(texts) == 1:
            return [_call_one(texts[0])]

        # Concurrent requests for batch embedding
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(_call_one, t): i for i, t in enumerate(texts)}
            results = [None] * len(texts)
            for future in concurrent.futures.as_completed(futures):
                idx = futures[future]
                results[idx] = future.result()
        return results
