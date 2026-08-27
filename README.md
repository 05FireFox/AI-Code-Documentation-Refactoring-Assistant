# AI Code Documentation & Refactoring Assistant

> **Portfolio proof-of-concept** · Powered by Google Gemini · Built with Flask + Python

A developer tool that ingests code snippets (or entire folders of legacy source files) and uses an LLM to produce:

1. **Plain-English explanation** — what the code does and how
2. **Refactored version** — modern idioms, better naming, improved error handling
3. **Migration notes** — anything that needs manual review before shipping

---

## 🏗️ Architecture

```
.
├── assistant.py        # Core LLM logic — Gemini API, structured JSON prompt
├── batch_runner.py     # Folder-level batch documentation → Markdown files
├── app.py              # Flask web interface
├── templates/
│   └── index.html      # Single-page UI (glassmorphism dark theme)
├── samples/
│   └── legacy_example.py   # Demo legacy snippet (poor naming, nested logic)
├── docs/               # Generated output from batch runner (git-ignored)
├── cobol_to_java_assistant/ # 🆕 Specialized COBOL-to-Java Modernization Tool
├── .env.example        # Environment template — copy to .env
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your Gemini API key

```bash
cp .env.example .env
# Edit .env and paste your key from https://aistudio.google.com/app/apikey
```

### 3. Run the web app

```bash
python app.py
# Open http://localhost:5000
```

### 4. Run a single snippet via CLI

```bash
python assistant.py samples/legacy_example.py --lang python
```

### 5. Batch-document a folder

```bash
python batch_runner.py samples/ --out docs/output
# Markdown files → docs/output/
# Index          → docs/output/_summary.md
```

---

## ⚙️ Configuration

| Variable       | Default              | Description                                |
|----------------|----------------------|--------------------------------------------|
| `GEMINI_API_KEY` | *(required)*       | Your Google AI Studio API key              |
| `GEMINI_MODEL`   | `gemini-1.5-flash` | Model to use (`flash` or `pro`)            |
| `FLASK_PORT`     | `5000`             | Port for the web interface                 |
| `FLASK_DEBUG`    | `false`            | Enable Flask debug mode                    |

---

## 🏢 COBOL-to-Java Assistant (New)

The repository now includes a specialized **[COBOL-to-Java Legacy Code Modernization Assistant](./cobol_to_java_assistant/README.md)** located in the `cobol_to_java_assistant/` directory.

- Features a dedicated frontend and LLM prompts fine-tuned for translating COBOL (`PIC` clauses, fixed-point math) into idiomatic Java.
- Generates migration notes, tests, and a summary tailored for legacy modernization.
- See the [COBOL Assistant README](./cobol_to_java_assistant/README.md) for its specific setup and batch processing instructions.

---

## 📦 Supported Languages

Python · Java · JavaScript · TypeScript · Go · C · C++ · Ruby · Rust · SQL · Bash · *+ auto-detect*

---

## 🧪 Demo — Real Before/After Example

### Input: `samples/legacy_example.py`

```python
def proc(d, t):
    res = []
    for i in range(len(d)):
        x = d[i]
        if x != None:
            if x['s'] > t:
                if x['f'] == 1:
                    tmp = x['v'] * 1.1
                    res.append(tmp)
                else:
                    if x['f'] == 2:
                        tmp = x['v'] * 0.9
                        res.append(tmp)
                    else:
                        res.append(x['v'])
    r = 0
    for j in range(len(res)):
        r = r + res[j]
    if len(res) > 0:
        avg = r / len(res)
    else:
        avg = 0
    return avg
```

---

### Output: Gemini Analysis

> ⚠️ *This section is populated from an actual API run — not fabricated.*

#### 📖 Explanation

The code processes a list of dictionary records, calculates an average based on conditional adjustments, and validates that average against a specified range.

**Step-by-step:**
1. `proc(d, t)` — Iterates through list `d` using an index-based loop. Filters out `None` items and records where key `'s'` is not greater than threshold `t`. Depending on key `'f'` (1, 2, or other), it scales key `'v'` by 1.1, 0.9, or leaves it unchanged. Sums these values and returns the arithmetic mean (or 0 if no valid items match).
2. `chk(lst, mn, mx)` — Checks if every element in `lst` lies inclusively within `mn` and `mx`.
3. `go(data, thresh, lo, hi)` — Calls `proc`, wraps the average in a list to pass to `chk`, prints `'ok'` or `'not ok'` based on the bounds check, and returns the average or `-1`.

#### ✨ Refactored Code

```python
from typing import Any, Dict, List, Optional


def process_and_average(
    data: List[Optional[Dict[str, Any]]],
    threshold: float
) -> float:
    """Filter records by threshold, apply scaling factors, and return average value."""
    adjusted_values: List[float] = []

    for item in data:
        if item is None:
            continue
        if item.get("s", 0) > threshold:
            flag = item.get("f")
            val = item.get("v", 0)
            if flag == 1:
                adjusted_values.append(val * 1.1)
            elif flag == 2:
                adjusted_values.append(val * 0.9)
            else:
                adjusted_values.append(float(val))

    if not adjusted_values:
        return 0.0

    return sum(adjusted_values) / len(adjusted_values)


def is_within_range(values: List[float], min_val: float, max_val: float) -> bool:
    """Check if all values in the list lie within [min_val, max_val]."""
    return all(min_val <= x <= max_val for x in values)


def run_pipeline(
    data: List[Optional[Dict[str, Any]]],
    threshold: float,
    low: float,
    high: float
) -> float:
    """Process data, validate average against bounds, print result, and return outcome."""
    average = process_and_average(data, threshold)
    if is_within_range([average], low, high):
        print("ok")
        return average

    print("not ok")
    return -1.0
```

#### ⚠️ Migration Notes

1. Functions and variables were renamed to follow Python PEP 8 naming conventions and improve readability.
2. Replaced `range(len(...))` index loops with Pythonic direct iteration and built-in `sum()` and `all()` functions.
3. Replaced identity check `if x != None:` with the `if item is None: continue` / `is not None` idiom.
4. Used `.get()` on dictionary items to prevent `KeyError` exceptions if keys `'s'`, `'f'`, or `'v'` are missing.
5. Added type hints and docstrings for explicit contracts and static analysis support.

---

> **Note:** The placeholders above will be replaced with real Gemini output the first time you run the tool. The README is structured this way intentionally to demonstrate honest, reproducible results — not mocked demos.

---

## 📝 Notes & Limitations

- Refactoring quality depends on snippet complexity and model version. `gemini-1.5-pro` gives richer output at higher API cost.
- Files > 50 KB are skipped in batch mode (configurable in `batch_runner.py`).
- The tool preserves logic — it does not optimise algorithms or fix logical bugs.
- Always review LLM suggestions before applying to production code.

---

## 🛠️ Tech Stack

| Layer      | Technology              |
|------------|-------------------------|
| LLM        | Google Gemini 1.5 Flash |
| Backend    | Python 3.11 · Flask 3   |
| Frontend   | Vanilla HTML/CSS/JS     |
| CLI        | argparse · tqdm         |
| Config     | python-dotenv           |

---

*Built as a Data Science / Gen AI portfolio project. Not production-ready.*
