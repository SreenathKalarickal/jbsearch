from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()

# Supported providers: "groq", "openai_compat", "ollama"
# "openai_compat" works with Together AI, OpenRouter, Mistral, etc.
_PROVIDER = os.getenv("LLM_PROVIDER", "groq")


def ask_llm(prompt: str) -> str:
    if _PROVIDER == "groq":
        return _ask_groq(prompt)
    if _PROVIDER == "openai_compat":
        return _ask_openai_compat(prompt)
    return _ask_ollama(prompt)


def embed(text: str) -> list[float]:
    try:
        return _embed_ollama(text)
    except Exception:
        return [0.0] * 768


# ---------------------------------------------------------------------------
# Groq
# ---------------------------------------------------------------------------

def _ask_groq(prompt: str) -> str:
    from groq import Groq
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    response = client.chat.completions.create(
        model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# OpenAI-compatible (Together AI, OpenRouter, Mistral, etc.)
# ---------------------------------------------------------------------------

def _ask_openai_compat(prompt: str) -> str:
    from openai import OpenAI
    client = OpenAI(
        api_key=os.getenv("OPENAI_COMPAT_API_KEY"),
        base_url=os.getenv("OPENAI_COMPAT_BASE_URL"),
    )
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_COMPAT_MODEL", "mistralai/Mixtral-8x7B-Instruct-v0.1"),
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Ollama (local)
# ---------------------------------------------------------------------------

def _ask_ollama(prompt: str) -> str:
    import ollama
    client = ollama.Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    response = client.chat(
        model=os.getenv("OLLAMA_LLM_MODEL", "llama3.2"),
        messages=[{"role": "user", "content": prompt}],
    )
    return response.message.content.strip()


def _embed_ollama(text: str) -> list[float]:
    import ollama
    client = ollama.Client(host=os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    response = client.embeddings(
        model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
        prompt=text,
    )
    return response.embedding
