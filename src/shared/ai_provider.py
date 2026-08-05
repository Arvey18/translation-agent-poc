from __future__ import annotations

import os

from openai import AzureOpenAI


def build_ai_client() -> tuple[AzureOpenAI, str, str]:
    """Build the DHL gateway OpenAI-compatible client and return (client, deployment, provider)."""
    gateway_key = os.getenv("AI_GATEWAY_API_KEY", "").strip()
    gateway_endpoint = os.getenv("AI_GATEWAY_ENDPOINT", "").strip()
    gateway_deployment = os.getenv("AI_GATEWAY_DEPLOYMENT", "").strip()
    gateway_api_version = os.getenv("AI_GATEWAY_API_VERSION", "2024-10-21").strip() or "2024-10-21"

    if not gateway_key:
        raise ValueError("AI_GATEWAY_API_KEY is required for AI-backed classification and translation.")
    if not gateway_endpoint:
        raise ValueError("AI_GATEWAY_ENDPOINT is required for AI-backed classification and translation.")
    if not gateway_deployment:
        raise ValueError("AI_GATEWAY_DEPLOYMENT is required for AI-backed classification and translation.")

    provider = "dhl-gateway"
    client = AzureOpenAI(
        azure_endpoint=gateway_endpoint.rstrip("/"),
        api_key=gateway_key,
        api_version=gateway_api_version,
    )
    return client, gateway_deployment, provider


__all__ = ["build_ai_client"]
