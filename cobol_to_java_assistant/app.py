import os
import json
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

from assistant import analyze_cobol, ConfigError, LLMError

# Load environment variables from the parent directory's .env file if running from within the subfolder
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
# Also try local if someone creates one
load_dotenv()

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the main single-page UI for COBOL-to-Java Migration."""
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    POST /analyze
    Request body (JSON): { "snippet": "..." }
    Response (JSON):
        200  { summary, java_code, migration_notes, test_recommendations }
        400  { error: "..." }   — bad request
        500  { error: "..." }   — LLM / config error
    """
    data = request.get_json(silent=True)

    if not data or "snippet" not in data:
        return jsonify({"error": "Request body must include a 'snippet' field."}), 400

    snippet = data.get("snippet", "").strip()

    if not snippet:
        return jsonify({"error": "Snippet must not be empty."}), 400

    try:
        result = analyze_cobol(snippet)
        return jsonify(result), 200

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except ConfigError as exc:
        return jsonify({"error": f"Configuration error: {exc}"}), 500

    except LLMError as exc:
        return jsonify({"error": f"LLM error: {exc}"}), 500

    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"Unexpected error: {exc}"}), 500


@app.route("/health")
def health():
    """Simple health-check endpoint."""
    return jsonify({"status": "ok", "app": "cobol-to-java-assistant"}), 200


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Use port 5001 to avoid conflicting with the main Python Code Assistant
    port = int(os.getenv("FLASK_PORT_COBOL", 5001))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"\n[*] COBOL-to-Java Assistant running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
