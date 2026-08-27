from __future__ import annotations

import json
import logging
import os

logger = logging.getLogger(__name__)

try:
    from google import genai
    _GENAI_AVAILABLE = True
except ImportError:
    _GENAI_AVAILABLE = False
    logger.warning("google-genai package not installed; LLM narration will be disabled.")

_MODEL_ID = "gemini-2.0-flash-lite"
_MAX_OUTPUT_TOKENS = 256
_TIMEOUT_SECONDS = 15


def _build_prompt(routine: dict) -> str:
    safe_routine = {}
    for step, info in routine.items():
        if info.get("status") == "no_safe_match":
            safe_routine[step] = {"status": "no_safe_match", "message": info.get("message", "")}
        else:
            safe_routine[step] = {
                "brand": info.get("brand"),
                "name": info.get("name"),
                "price": info.get("price"),
                "reasons": info.get("reasons", []),
                "status": info.get("status"),
            }

    routine_json = json.dumps(safe_routine, indent=2)

    return f"""You are a friendly, knowledgeable skincare assistant.
A recommendation system has already selected the following routine for a user.
Your task is to write a warm, 2-4 sentence plain-language summary of the routine
and why the products work well together.

STRICT RULES:
1. Only reference brands, product names, and ingredients that appear in the JSON below.
2. Never invent a product, ingredient, price, or skincare claim not present in the JSON.
3. Do not suggest adding or swapping any products.
4. End with exactly one brief, generic sentence reminding the user to patch-test
   new products before full application, as individual skin reactions vary.
5. Keep your total response under 100 words.

Routine JSON:
{routine_json}

Write your summary now:"""


def generate_routine_narrative(routine: dict) -> str | None:
    if not _GENAI_AVAILABLE:
        return None

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.debug("GEMINI_API_KEY not set; skipping LLM narration.")
        return None

    try:
        client = genai.Client(api_key=api_key)
        prompt = _build_prompt(routine)

        response = client.models.generate_content(
            model=_MODEL_ID,
            contents=prompt,
            config={
                "max_output_tokens": _MAX_OUTPUT_TOKENS,
                "temperature": 0.4,
            },
        )

        text = response.text
        if not text or not text.strip():
            logger.warning("Gemini returned an empty response; falling back.")
            return None

        return text.strip()

    except Exception as exc:
        logger.warning("LLM narration failed (%s: %s); falling back.", type(exc).__name__, exc)
        return None
