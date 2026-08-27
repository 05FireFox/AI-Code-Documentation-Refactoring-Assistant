"""
assistant.py
============
Core LLM interaction module for the COBOL-to-Java Modernization Assistant.
Uses Google Gemini API to analyze COBOL code snippets and return structured JSON output
containing the Java rewrite, migration notes, and test cases.

Public API
----------
    analyze_cobol(snippet: str) -> dict
        Returns a dict with keys: summary, java_code, migration_notes, test_recommendations
"""

import os
import json
import textwrap
from dotenv import load_dotenv

# Load from parent if exists
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
load_dotenv()

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")

MAX_SNIPPET_CHARS = 30_000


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
    You are an expert enterprise software architect specializing in legacy mainframe 
    modernization, specifically migrating COBOL applications to modern, idiomatic Java.
    Your task is to analyze COBOL code snippets and return a structured JSON response 
    — nothing else, no markdown fences, no prose outside the JSON object.

    The JSON object MUST have exactly these top-level keys:

    {
      "summary": "<plain-English description of the business logic, written for a non-technical stakeholder. Identify key divisions, file handling, and control-flow blocks.>",
      "java_code": "<complete refactored version in modern Java as a single string with \\n for newlines. Map COBOL data structures (PIC clauses, working-storage vars) to appropriate Java types/classes. Preserve exact business logic, including edge cases and validation rules — NO silent simplification.>",
      "migration_notes": [
        "<point 1: Flag COBOL-specific behaviors needing human review before production (e.g., fixed-point/decimal arithmetic, implicit type conversion, file I/O assumptions, GOTO-based control flow).>",
        "<point 2>",
        ...
      ],
      "test_recommendations": [
        "<test case 1: Auto-generate suggested test cases (including edge cases) to validate that the Java output behaves identically to the original COBOL.>",
        "<test case 2>",
        ...
      ]
    }

    Rules:
    - migration_notes must be a JSON array of strings.
    - test_recommendations must be a JSON array of strings (minimum 3 items recommended).
    - java_code must be a single string (not an array or object).
    - Do NOT wrap the response in ```json``` fences.
    - Do NOT wrap the java_code in ```java``` fences inside the string.
    - Preserve the original COBOL logic exactly — map it closely to Java classes and methods.
""")

USER_PROMPT_TEMPLATE = textwrap.dedent("""\
    COBOL Code Snippet:
    ```cobol
    {snippet}
    ```

    Analyse this COBOL code and return the migration payload as a JSON object as instructed.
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
            "Ensure you have a .env file with your key from https://aistudio.google.com/app/apikey"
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

def analyze_cobol(snippet: str) -> dict:
    """
    Analyse a COBOL snippet using Gemini and return a structured migration payload.

    Parameters
    ----------
    snippet : str
        Source COBOL code to migrate.

    Returns
    -------
    dict with keys:
        summary              (str)   — plain-English description
        java_code            (str)   — modernised Java version
        migration_notes      (list)  — items needing manual review
        test_recommendations (list)  — suggested test cases

    Raises
    ------
    ConfigError  — if GEMINI_API_KEY is missing
    LLMError     — if the API call fails or returns unparseable JSON
    ValueError   — if snippet is empty or exceeds MAX_SNIPPET_CHARS
    """
    # --- input validation ---
    snippet = snippet.strip()
    if not snippet:
        raise ValueError("COBOL code snippet must not be empty.")
    if len(snippet) > MAX_SNIPPET_CHARS:
        raise ValueError(
            f"Snippet exceeds {MAX_SNIPPET_CHARS:,} characters. "
            "Trim the input or use batch mode on individual files."
        )

    # --- build prompt ---
    user_prompt = USER_PROMPT_TEMPLATE.format(snippet=snippet)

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
                temperature=0.1, # Low temperature for accurate code translation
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
    required = {"summary", "java_code", "migration_notes", "test_recommendations"}
    missing = required - set(result.keys())
    if missing:
        raise LLMError(
            f"Gemini response is missing expected keys: {missing}\n"
            f"Raw response:\n{raw_text[:500]}"
        )

    # Normalise lists
    if isinstance(result["migration_notes"], str):
        result["migration_notes"] = [result["migration_notes"]]
    if isinstance(result["test_recommendations"], str):
        result["test_recommendations"] = [result["test_recommendations"]]

    return result
