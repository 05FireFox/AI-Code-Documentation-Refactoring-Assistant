"""
app.py
======
Flask web interface for the AI Code Documentation & Refactoring Assistant.

Routes
------
    GET  /           — Main UI (single-page app)
    POST /analyze    — JSON API: { snippet, language } → analysis result
    GET  /health     — Health-check endpoint

Run
---
    python app.py
    # or
    flask --app app run --debug
"""

import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from assistant import analyze_code, ConfigError, LLMError, SUPPORTED_LANGUAGES

load_dotenv()

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the main single-page UI."""
    return render_template("index.html", languages=SUPPORTED_LANGUAGES)


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    POST /analyze
    Request body (JSON): { "snippet": "...", "language": "python" }
    Response (JSON):
        200  { language, explanation, refactored_code, migration_notes }
        400  { error: "..." }   — bad request
        500  { error: "..." }   — LLM / config error
    """
    data = request.get_json(silent=True)

    if not data or "snippet" not in data:
        return jsonify({"error": "Request body must include a 'snippet' field."}), 400

    snippet  = data.get("snippet", "").strip()
    language = data.get("language", "auto").strip() or "auto"

    if not snippet:
        return jsonify({"error": "Snippet must not be empty."}), 400

    try:
        result = analyze_code(snippet, language=language)
        return jsonify(result), 200

    except (ValueError,) as exc:
        return jsonify({"error": str(exc)}), 400

    except ConfigError as exc:
        return jsonify({"error": f"Configuration error: {exc}"}), 500

    except LLMError as exc:
        return jsonify({"error": f"LLM error: {exc}"}), 500

    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Unexpected error: {exc}"}), 500


@app.route("/health")
def health():
    """Simple health-check used by batch_runner and monitoring."""
    return jsonify({"status": "ok", "model": os.getenv("GEMINI_MODEL", "gemini-1.5-flash")}), 200


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port  = int(os.getenv("FLASK_PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"\n[*] Code Assistant running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
