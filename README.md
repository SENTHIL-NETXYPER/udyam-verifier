# Udyam Registration Verifier

A lightweight, robust command-line and interactive automation utility to verify Udyam registration certificates using the official Indian government portal. It solves visual CAPTCHAs automatically using `ddddocr` and checks registration validity, matching optional enterprise details (name and email).

## Project Structure
```text
udyam-verifier/
├── pyproject.toml        # UV project configuration
├── requirements.txt      # Pip dependency manifest
├── README.md             # Documentation
├── .gitignore            # Version control exclusions (ignores CAPTCHA screenshots, virtualenvs, etc.)
├── .python-version       # Python version pin
├── main.py               # Main CLI and interactive entry point
└── verifier.py           # Core Playwright automation and OCR functions
```

## Setup & Installation

Make sure you have [Python 3.11+](https://www.python.org/) installed. 

### Method 1: Using `uv` (Recommended)
1. Synchronize the environment:
   ```bash
   uv sync
   ```
2. Install the Playwright Chromium browser:
   ```bash
   uv run playwright install chromium
   ```

### Method 2: Using standard `pip`
1. Create a virtual environment and activate it:
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install the Playwright Chromium browser:
   ```bash
   playwright install chromium
   ```

## Usage

You can run the script in two modes:

### 1. Interactive Mode
If run without arguments, the tool enters an interactive wizard prompting you for details:
```bash
uv run main.py
# OR
python main.py
```
**Prompts:**
* **Udyam Registration Number**: (e.g. `UDYAM-TN-24-0172309`)
* **Company Name to verify** (Optional): Enter a name to verify if it exists in the certificate.
* **Email to verify** (Optional): Enter an email to verify if it exists in the certificate.
* **Run in headless mode** (y/N): Choose whether to run the browser in the background.

### 2. Command Line Interface (CLI) Mode
Provide arguments directly to run the verification program in a non-interactive/automated pipeline:
```bash
uv run main.py --udyam <UDYAM_ID> --company "<NAME>" --email "<EMAIL>" --headless
# OR
python main.py -u <UDYAM_ID> -c "<NAME>" -e "<EMAIL>" --headless
```

#### CLI Parameters:
* `-u`, `--udyam`: **[Required]** The Udyam Registration Number.
* `-c`, `--company`: *[Optional]* Company name to match.
* `-e`, `--email`: *[Optional]* Email address to match.
* `--headless`: *[Optional flag]* Runs the browser in headless mode (no visual window, runs in background).

---

## Safety Features & Technical Details
* **Secure Exclusions**: The `.gitignore` is configured to prevent temporary files, credential folders, and CAPTCHA screenshots (`captcha.png`) from being committed to GitHub.
* **Unicode Support**: Configured to force UTF-8 console output stream encoding on Windows to prevent `UnicodeEncodeError` crashes from package startup banners (like `ddddocr`).
* **NumPy Compatibility**: pinned to `numpy<2` to prevent ABI incompatibility with `onnxruntime` bindings.
