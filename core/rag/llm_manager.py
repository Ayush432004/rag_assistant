"""
LLM Manager — Load and manage LLM (HuggingFace Router, Local Ollama, or OpenAI-compatible API).
"""

import logging
import os

import requests

from config.settings import LLM_TEMPERATURE

logger = logging.getLogger(__name__)


class LLMManager:
    """Loads and provides a LangChain chat LLM instance."""

    def __init__(
        self,
        model_path=None,
        provider="HuggingFace (Llama-3.1)",
        ollama_model="qwen2.5:3b",
        temperature=LLM_TEMPERATURE,
        api_key="",
        base_url="",
        model_name="",
        ollama_base_url="http://localhost:11434",
    ):
        self.provider = provider
        self.temperature = float(temperature)

        if "Ollama" in provider:
            self.llm = self._init_ollama(ollama_model, ollama_base_url)
        elif "OpenAI" in provider:
            self.llm = self._init_openai_compatible(api_key, base_url, model_name)
        else:
            self.llm = self._init_huggingface(api_key)

    def _init_ollama(self, ollama_model: str, base_url: str):
        logger.info("Initializing Local Ollama (%s)", ollama_model)
        try:
            resp = requests.get(f"{base_url.rstrip('/')}/api/tags", timeout=2)
            resp.raise_for_status()
            models_data = resp.json().get("models", [])
            available = [m.get("name", "") for m in models_data]
            if available and not any(
                m == ollama_model or m.split(":")[0] == ollama_model.split(":")[0]
                for m in available
            ):
                logger.warning(
                    "Ollama model '%s' not found in local tags: %s", ollama_model, available
                )
        except Exception as exc:
            raise ConnectionError(
                f"Local Ollama server is not reachable at {base_url}. "
                f"Start Ollama (`ollama serve`) and pull `{ollama_model}`. ({exc})"
            ) from exc

        try:
            try:
                from langchain_ollama import ChatOllama
            except ImportError:
                from langchain_community.chat_models import ChatOllama

            llm = ChatOllama(
                model=ollama_model,
                base_url=base_url,
                temperature=self.temperature,
                num_ctx=16384,
            )
            logger.info("LLM initialized successfully via Local Ollama")
            return llm
        except Exception as exc:
            raise RuntimeError(
                f"Failed to initialize Local Ollama ({ollama_model}): {exc}"
            ) from exc

    def _init_huggingface(self, explicit_api_key: str):
        logger.info("Initializing HuggingFace Llama 3.1 8B API")
        hf_token = (explicit_api_key or os.environ.get("HF_TOKEN", "")).strip()
        if not hf_token:
            raise ValueError(
                "HF_TOKEN is not set. Add HF_TOKEN to .env, enter it in Workspace Settings, "
                "or switch to Local Ollama."
            )

        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model="meta-llama/Llama-3.1-8B-Instruct:novita",
            api_key=hf_token,
            base_url="https://router.huggingface.co/v1",
            temperature=self.temperature,
        )
        logger.info("LLM initialized successfully via HuggingFace API")
        return llm

    def _init_openai_compatible(self, explicit_api_key: str, base_url: str, model_name: str):
        key = (explicit_api_key or os.environ.get("OPENAI_API_KEY", "")).strip()
        if not key:
            raise ValueError(
                "API key is required for OpenAI-Compatible mode. "
                "Enter your API key in Workspace Settings or set OPENAI_API_KEY in .env."
            )

        resolved_base = (base_url or os.environ.get("OPENAI_BASE_URL", "")).strip()
        resolved_model = (
            model_name or os.environ.get("OPENAI_MODEL", "") or "gpt-4o-mini"
        ).strip()

        from langchain_openai import ChatOpenAI

        kwargs = {
            "model": resolved_model,
            "api_key": key,
            "temperature": self.temperature,
        }
        if resolved_base:
            kwargs["base_url"] = resolved_base

        llm = ChatOpenAI(**kwargs)
        logger.info("LLM initialized via OpenAI-compatible API (%s)", resolved_model)
        return llm

    def get_llm(self):
        """Return the LangChain-compatible LLM instance."""
        return self.llm
