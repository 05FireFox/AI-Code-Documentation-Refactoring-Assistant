"""
assistant.py
============
Core LLM interaction module for the AI Code Documentation & Refactoring Assistant.
Uses Google Gemini API to analyze code snippets and return structured JSON output.

Public API
----------
    analyze_code(snippet: str, language: str = "auto") -> dict
        Returns a dict with keys: language, explanation, refactored_code, migration_notes
"""

import os
import json
import textwrap
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

SUPPORTED_LANGUAGES = [
    "python", "java", "javascript", "typescript",
    "c", "cpp", "go", "ruby", "rust", "sql", "bash", "auto",
]

MAX_SNIPPET_CHARS = 30_000  # ~7 500 tokens — safe limit


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class LLMError(Exception):
    """Raised when the LLM API call fails or returns unparseable output."""


class ConfigError(Exception):
    """Raised when the Gemini API key is missing or invalid."""


# ---------------------------------------------------------------------------
# Prompt template
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = textwrap.dedent("""\
    You are an expert software engineer and code reviewer with deep knowledge of
    Python, Java, JavaScript/TypeScript, Go, C/C++, and other mainstream languages.
    Your task is to analyse code snippets submitted by developers and return a
    structured JSON response — nothing else, no markdown fences, no prose outside
    the JSON object.

    The JSON object MUST have exactly these top-level keys:

    {
      "language": "<detected or provided language name>",
      "explanation": "<plain-English description: what the code does, its purpose,
                       how it works step-by-step, any notable patterns or pitfalls>",
      "refactored_code": "<complete refactored version as a single string with \\n
                           for newlines; include inline comments where useful;
                           apply modern idioms, better naming, improved structure,
                           and proper error handling>",
      "migration_notes": [
        "<point 1: anything that needs human review, e.g. side-effects, globals,
          I/O assumptions, library-specific behaviour, breaking changes>",
        "<point 2>",
        ...
      ]
    }

    Rules:
    - migration_notes must be a JSON array of strings (minimum 1 item).
    - refactored_code must be a single string (not an array or object).
    - Do NOT wrap the response in ```json``` fences.
    - Preserve the original logic exactly — only improve style and safety.
    - If the snippet is in a language you cannot identify, set language to "unknown"
      and still provide a best-effort explanation.
""")

USER_PROMPT_TEMPLATE = textwrap.dedent("""\
    Language hint: {language}

    Code snippet:
    ```
    {snippet}
    ```

    Analyse this code and return the JSON object as instructed.
""")


# ---------------------------------------------------------------------------
# Gemini client initialisation (lazy singleton)
# ---------------------------------------------------------------------------

_client = None


def _get_client():
    """Return a cached Gemini GenerativeModel, initialising on first call."""
    global _client
    if _client is not None:
        return _client

    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        raise ConfigError(
            "GEMINI_API_KEY is not set.  "
            "Copy .env.example to .env and add your key from "
            "https://aistudio.google.com/app/apikey"
        )

    try:
        from google import genai  # noqa: PLC0415
        from google.genai import types  # noqa: PLC0415
    except ImportError as exc:
        raise ConfigError(
            "google-genai is not installed.  "
            "Run: pip install google-genai"
        ) from exc

    client = genai.Client(api_key=GEMINI_API_KEY)
    _client = client
    return _client


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def analyze_code(snippet: str, language: str = "auto") -> dict:
    """
    Analyse a code snippet using Gemini and return a structured result.

    Parameters
    ----------
    snippet : str
        Source code to analyse (any supported language).
    language : str, optional
        Language hint (e.g. 'python', 'java').  Defaults to 'auto' (Gemini detects).

    Returns
    -------
    dict with keys:
        language         (str)   — detected/provided language
        explanation      (str)   — plain-English description
        refactored_code  (str)   — modernised version
        migration_notes  (list)  — strings flagging items needing manual review

    Raises
    ------
    ConfigError  — if GEMINI_API_KEY is missing
    LLMError     — if the API call fails or returns unparseable JSON
    ValueError   — if snippet is empty or exceeds MAX_SNIPPET_CHARS
    """
    # --- input validation ---
    snippet = snippet.strip()
    if not snippet:
        raise ValueError("Code snippet must not be empty.")
    if len(snippet) > MAX_SNIPPET_CHARS:
        raise ValueError(
            f"Snippet exceeds {MAX_SNIPPET_CHARS:,} characters. "
            "Trim the input or use batch mode on individual files."
        )

    language = language.lower().strip() if language else "auto"

    # --- build prompt ---
    user_prompt = USER_PROMPT_TEMPLATE.format(
        language=language if language != "auto" else "unknown / auto-detect",
        snippet=snippet,
    )

    # --- call API ---
    try:
        from google import genai  # noqa: PLC0415
        from google.genai import types  # noqa: PLC0415

        client = _get_client()
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.2,
                max_output_tokens=8192,
            ),
        )
        raw_text = response.text
    except ConfigError:
        raise
    except Exception as exc:
        raise LLMError(f"Gemini API call failed: {exc}") from exc

    # --- parse JSON ---
    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        # Attempt to strip accidental markdown fences
        cleaned = raw_text.strip().removeprefix("```json").removesuffix("```").strip()
        try:
            result = json.loads(cleaned)
        except json.JSONDecodeError as exc2:
            raise LLMError(
                f"Gemini returned non-JSON output.\n"
                f"Raw response (first 500 chars):\n{raw_text[:500]}"
            ) from exc2

    # --- validate required keys ---
    required = {"language", "explanation", "refactored_code", "migration_notes"}
    missing = required - set(result.keys())
    if missing:
        raise LLMError(
            f"Gemini response is missing expected keys: {missing}\n"
            f"Raw response:\n{raw_text[:500]}"
        )

    # Normalise migration_notes to always be a list
    if isinstance(result["migration_notes"], str):
        result["migration_notes"] = [result["migration_notes"]]

    return result


# ---------------------------------------------------------------------------
# CLI entry point (single-snippet quick test)
# ---------------------------------------------------------------------------

def _cli():
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Analyse a single code snippet via Gemini."
    )
    parser.add_argument("file", nargs="?", help="Path to a source file (or omit to read stdin)")
    parser.add_argument("--lang", default="auto", choices=SUPPORTED_LANGUAGES,
                        help="Language hint (default: auto)")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    if args.file:
        with open(args.file, encoding="utf-8") as fh:
            snippet = fh.read()
    else:
        print("Paste your code snippet below. Press Ctrl+Z (Windows) or Ctrl+D (Unix) when done:")
        snippet = sys.stdin.read()

    print("\n[*] Analysing with Gemini...\n")
    result = analyze_code(snippet, language=args.lang)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("=" * 72)
        print(f"  LANGUAGE : {result['language']}")
        print("=" * 72)
        print("\n[EXPLANATION]\n")
        print(textwrap.fill(result["explanation"], width=80))
        print("\n[REFACTORED CODE]\n")
        print(result["refactored_code"])
        print("\n[MIGRATION NOTES]\n")
        for i, note in enumerate(result["migration_notes"], 1):
            print(f"  {i}. {note}")
        print()


if __name__ == "__main__":
    _cli()
