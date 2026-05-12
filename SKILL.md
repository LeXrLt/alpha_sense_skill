# AlphaSense Search & Download Skill

Search for documents on AlphaSense and download the top results as PDF files.

## Quick Start

```bash
# Example: search for "推特" and download top 10 results
python search_and_download.py "推特"

# Search for "Tesla" and download top 5 results
python search_and_download.py "Tesla" -n 5
```

## Usage

```
python search_and_download.py <keyword> [-n COUNT]
```

- **keyword** (required): Search keyword, supports any language (e.g. `Tesla`, `百度`, `推特`, `Nvidia earnings`)
- **-n / --count** (optional): Number of results to download, default `10`

Downloaded PDFs are saved to `output/<keyword>/`.

---

## Environment Setup

### 1. Environment Variables

Create a `.env` file in the skill directory:

```bash
# Required
ALPHA_SENSE_EMAIL=your_email@example.com
ALPHA_SENSE_PASSWORD=your_password

# Optional
ALPHA_SENSE_OUTPUT_DIR=/custom/output/path   # default: ./output
ALPHA_SENSE_DEBUG=false                       # set to 'true' for screenshots
ALPHA_SENSE_SPA_WAIT=30                       # seconds to wait for SPA render
```

### 2. Runtime Environment Check

Before running this skill, the agent must verify:

#### a) Chrome/Chromium Browser

```bash
# Check if chromium is installed
which chromium || which chromium-browser || which google-chrome

# If not installed (Ubuntu/Debian):
sudo apt-get update && sudo apt-get install -y chromium-browser

# If not installed (Arch):
sudo pacman -S chromium
```

#### b) ChromeDriver

```bash
# Check if chromedriver is installed
which chromedriver

# Check version matches browser
chromedriver --version
chromium --version

# If not installed (Ubuntu/Debian):
sudo apt-get install -y chromium-chromedriver

# If versions don't match, download matching version:
# https://googlechromelabs.github.io/chrome-for-testing/
```

#### c) Python Virtual Environment

```bash
# Navigate to skill directory
cd /path/to/alpha_sense_skill

# Create venv if not exists
python3 -m venv .venv

# Activate
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Verify Setup

```bash
# Quick verification (will check login and exit)
source .venv/bin/activate
python search_and_download.py --help
```

---

## How It Works

1. **Login**: Uses a persistent Chrome profile (`chrome_profile/`) to store Auth0 tokens in localStorage. First run requires full login; subsequent runs auto-authenticate via refresh_token.
2. **Search**: Opens AlphaSense Generative Search, creates a new thread, and submits the keyword.
3. **Results**: Waits for the Results panel to populate with document items.
4. **Download**: Clicks each result, waits for the document viewer, clicks Download, handles confirmation dialogs, and monitors the filesystem for completed downloads.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Login fails every time | Delete `chrome_profile/` to reset, then re-run |
| No results found | Ensure keyword matches content in your AlphaSense subscription |
| Download timeout | Set `ALPHA_SENSE_DEBUG=true` and check screenshots |
| ChromeDriver version mismatch | Install chromedriver matching your browser version |
| Session expired | Just re-run — the script will do a fresh login if refresh_token is expired |

## File Structure

```
alpha_sense_skill/
├── search_and_download.py   # Main entry point
├── skill.json               # Skill manifest for agent
├── SKILL.md                 # This file
├── requirements.txt         # Python dependencies
├── .env                     # Credentials (git-ignored)
├── chrome_profile/          # Persistent browser state (git-ignored)
├── output/                  # Downloaded PDFs (git-ignored)
└── screenshots/             # Debug screenshots (git-ignored)
```
