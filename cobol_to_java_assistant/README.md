# COBOL-to-Java Legacy Code Modernization Assistant

An AI-powered tool designed to accelerate the modernization of legacy COBOL mainframe applications into idiomatic Java, powered by Google Gemini API. This project demonstrates how Generative AI can be applied to complex legacy codebases to produce high-quality refactorings, migration insights, and test cases.

## Architecture & Features

This project is built using Python and Flask, with a structured JSON prompting strategy for the LLM.

- **Frontend**: A modern, glassmorphism-inspired Single Page Application (SPA) providing a side-by-side view of the original COBOL code and the modernized migration package.
- **Backend (Flask)**: Serves the SPA and handles LLM interactions.
- **LLM Engine**: Utilizes Google Gemini's structured JSON output mode to guarantee a consistent schema:
  - `summary`: Plain-English explanation of the business logic.
  - `java_code`: The fully translated Java equivalent.
  - `migration_notes`: A list of potential risks and manual review points (e.g., fixed-point math, implicit conversions).
  - `test_recommendations`: Suggested edge cases and test scenarios to validate parity.
- **Batch Processing**: A CLI tool (`batch_runner.py`) capable of processing entire directories of COBOL files and generating markdown-based migration reports.

## Setup & Execution

### Prerequisites
1. Python 3.9+
2. A Google Gemini API Key

### Installation

1. Navigate to the project directory:
   ```bash
   cd cobol_to_java_assistant
   ```
2. Ensure dependencies are installed (requires `flask`, `python-dotenv`, and `google-genai`):
   ```bash
   pip install -r ../requirements.txt
   ```
3. Set your API Key in the `.env` file at the root level:
   ```env
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-1.5-pro
   ```

### Running the Web UI

Start the Flask server on port 5001:

```bash
python app.py
```

Access the UI at `http://localhost:5001`. You can paste your own COBOL snippets or load the provided `payroll.cbl` and `interest.cbl` samples.

### Running Batch Mode

To process a folder of COBOL files and generate Markdown reports:

```bash
python batch_runner.py samples/ output/
```

This will read all `.cbl` and `.cob` files in `samples/`, generate a markdown report for each in `output/`, and create a `manifest.json`.

## Prompt Design & Lessons Learned

- **Structured Output Over Text**: Extracting legacy logic into multiple dimensions (Summary, Code, Notes, Tests) requires strict adherence to JSON. The `SYSTEM_PROMPT` enforces JSON syntax and prevents Gemini from injecting markdown fences *inside* the JSON fields.
- **Preventing Simplification**: LLMs tend to over-simplify legacy code or remove redundant-looking assignments. The prompt explicitly requires "NO silent simplification" to ensure exact parity with the original control flows.
- **Low Temperature**: We use a very low temperature (`0.1`) to ensure the Java output remains deterministic and accurately maps the COBOL data structures (PIC clauses).
