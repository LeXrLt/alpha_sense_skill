#!/bin/bash
# AlphaSense Skill - Environment Setup & Verification Script
# Run this script to check and set up all runtime dependencies.

set -e

SKILL_DIR="$(cd "$(dirname "$0")" && pwd)"
echo "=== AlphaSense Skill Environment Check ==="
echo "Skill directory: $SKILL_DIR"
echo ""

# --- 1. Check Chrome/Chromium ---
echo "--- [1/4] Checking Chrome/Chromium browser ---"
CHROME_BIN=""
for bin in chromium chromium-browser google-chrome; do
    if command -v "$bin" &>/dev/null; then
        CHROME_BIN="$(command -v "$bin")"
        break
    fi
done

if [ -z "$CHROME_BIN" ]; then
    echo "  ✗ Chrome/Chromium NOT found."
    echo "  Install with:"
    echo "    Ubuntu/Debian: sudo apt-get install -y chromium-browser"
    echo "    Arch:          sudo pacman -S chromium"
    echo ""
    exit 1
else
    CHROME_VERSION=$("$CHROME_BIN" --version 2>/dev/null || echo "unknown")
    echo "  ✓ Found: $CHROME_BIN ($CHROME_VERSION)"
fi
echo ""

# --- 2. Check ChromeDriver ---
echo "--- [2/4] Checking ChromeDriver ---"
CHROMEDRIVER_BIN=""
for bin in chromedriver; do
    if command -v "$bin" &>/dev/null; then
        CHROMEDRIVER_BIN="$(command -v "$bin")"
        break
    fi
done

if [ -z "$CHROMEDRIVER_BIN" ]; then
    echo "  ✗ ChromeDriver NOT found."
    echo "  Install with:"
    echo "    Ubuntu/Debian: sudo apt-get install -y chromium-chromedriver"
    echo "    Or download from: https://googlechromelabs.github.io/chrome-for-testing/"
    echo ""
    exit 1
else
    CD_VERSION=$("$CHROMEDRIVER_BIN" --version 2>/dev/null || echo "unknown")
    echo "  ✓ Found: $CHROMEDRIVER_BIN ($CD_VERSION)"
fi
echo ""

# --- 3. Python Virtual Environment ---
echo "--- [3/4] Checking Python virtual environment ---"
VENV_DIR="$SKILL_DIR/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo "  Creating virtual environment at $VENV_DIR ..."
    python3 -m venv "$VENV_DIR"
    echo "  ✓ Virtual environment created."
else
    echo "  ✓ Virtual environment exists: $VENV_DIR"
fi

# Activate and install deps
source "$VENV_DIR/bin/activate"
echo "  Installing/upgrading Python dependencies..."
pip install -q --upgrade pip
pip install -q -r "$SKILL_DIR/requirements.txt"
echo "  ✓ Dependencies installed."
echo ""

# --- 4. Check .env configuration ---
echo "--- [4/4] Checking .env configuration ---"
ENV_FILE="$SKILL_DIR/.env"

if [ ! -f "$ENV_FILE" ]; then
    echo "  ✗ .env file NOT found at $ENV_FILE"
    echo "  Creating template .env file..."
    cat > "$ENV_FILE" <<'EOF'
# AlphaSense Credentials (required)
ALPHA_SENSE_EMAIL=
ALPHA_SENSE_PASSWORD=

# Optional settings
# ALPHA_SENSE_OUTPUT_DIR=./output
# ALPHA_SENSE_DEBUG=false
# ALPHA_SENSE_SPA_WAIT=30
EOF
    echo "  ✓ Template .env created. Please edit it with your credentials:"
    echo "    $ENV_FILE"
    echo ""
    exit 1
else
    # Check if credentials are filled
    source "$ENV_FILE" 2>/dev/null || true
    if [ -z "$ALPHA_SENSE_EMAIL" ] || [ -z "$ALPHA_SENSE_PASSWORD" ]; then
        echo "  ⚠ .env exists but ALPHA_SENSE_EMAIL or ALPHA_SENSE_PASSWORD is empty."
        echo "  Please edit: $ENV_FILE"
        exit 1
    else
        echo "  ✓ .env configured (email: $ALPHA_SENSE_EMAIL)"
    fi
fi
echo ""

# --- Summary ---
echo "=== All checks passed! ==="
echo ""
echo "Usage:"
echo "  source $VENV_DIR/bin/activate"
echo "  python $SKILL_DIR/search_and_download.py \"<keyword>\" [-n COUNT]"
echo ""
echo "Examples:"
echo "  python $SKILL_DIR/search_and_download.py \"Tesla\""
echo "  python $SKILL_DIR/search_and_download.py \"百度\" -n 5"
echo ""
