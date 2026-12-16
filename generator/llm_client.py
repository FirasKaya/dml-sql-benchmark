"""
NL-to-SQL Transactions - LLM Client Interface
LocalClient: an OpenAI-compatible server (llama.cpp llama-server) running the open-weight GGUF models of the
evaluation on TRUBA. The model names start with 'local/'.
"""

import os
import time
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:  # the generation environment on TRUBA does not need a .env file
    load_dotenv = None

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
if load_dotenv is not None:
    if ENV_PATH.exists():
        load_dotenv(dotenv_path=ENV_PATH)
    else:
        load_dotenv()

SYSTEM_MESSAGE = "You are a PostgreSQL developer. Output only valid SQL transactions inside ```sql codeblocks."

# Open-weight models served by llama.cpp on TRUBA. Key: model name used in the cache.
# gguf: file under the models directory on TRUBA; gpus: V100 16 GB GPUs needed for the weights plus KV cache;
# max_tokens: output limit; chat_template_kwargs: passed to llama-server's chat template.
LOCAL_MODELS = {
    "local/omnisql-32b-q8_0": {"gguf": "omnisql-32b/OmniSQL-32B.Q8_0.gguf", "gpus": 4, "max_tokens": 2048},
    "local/qwen2.5-coder-32b-instruct-q8_0": {
        "gguf": "qwen2.5-coder-32b/qwen2.5-coder-32b-instruct-q8_0.gguf", "gpus": 4, "max_tokens": 2048},
    "local/xiyansql-qwencoder-32b-2504-q8_0": {
        "gguf": "xiyansql-32b/XiYanSQL-QwenCoder-32B-2504.Q8_0.gguf", "gpus": 4, "max_tokens": 2048},
    "local/qwen3-coder-30b-a3b-instruct-q8_0": {
        "gguf": "qwen3-coder-30b-a3b/Qwen3-Coder-30B-A3B-Instruct-Q8_0.gguf", "gpus": 4, "max_tokens": 2048},
    "local/omnisql-7b-q8_0": {"gguf": "omnisql-7b/OmniSQL-7B.Q8_0.gguf", "gpus": 1, "max_tokens": 2048},
    "local/qwen2.5-coder-7b-instruct-q8_0": {
        "gguf": "qwen2.5-coder-7b/qwen2.5-coder-7b-instruct-q8_0.gguf", "gpus": 1, "max_tokens": 2048},
    # Reasoning effort 'low'; the reasoning text is returned separately by llama-server.
    "local/gpt-oss-20b-mxfp4": {"gguf": "gpt-oss-20b/gpt-oss-20b-MXFP4.gguf", "gpus": 1, "max_tokens": 4096,
                                "chat_template_kwargs": {"reasoning_effort": "low"}},
}


class LocalClient:
    """OpenAI-compatible endpoint of a llama.cpp server (llama-server) on TRUBA.
    The server URL comes from LOCAL_LLM_BASE_URL (default http://127.0.0.1:8080/v1)."""

    def __init__(self, model: str, base_url: Optional[str] = None):
        from openai import OpenAI

        if model not in LOCAL_MODELS:
            raise ValueError(f"Unknown local model {model}; known: {sorted(LOCAL_MODELS)}")
        self.model = model
        self.config = LOCAL_MODELS[model]
        self.base_url = base_url or os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:8080/v1")
        self.client = OpenAI(base_url=self.base_url, api_key="not-needed", timeout=1800)

    def generate(self, prompt: str, temperature: float = 0.1, max_retries: int = 8) -> str:
        extra_body = {}
        if self.config.get("chat_template_kwargs"):
            extra_body["chat_template_kwargs"] = self.config["chat_template_kwargs"]
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": SYSTEM_MESSAGE},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=temperature,
                    max_tokens=self.config["max_tokens"],
                    extra_body=extra_body or None,
                )
                return response.choices[0].message.content or ""
            except Exception as e:
                if attempt < max_retries - 1:
                    time.sleep(10.0 * (attempt + 1))
                else:
                    raise e
        return ""


def make_client(model: str):
    """Returns the client for a model name ('local/...', served by the llama.cpp server)."""
    if not model.startswith("local/"):
        raise ValueError(f"Unknown model {model}; model names start with 'local/', see LOCAL_MODELS.")
    return LocalClient(model)
