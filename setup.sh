#!/bin/bash
# setup.sh  -  One-shot environment setup for the surveillance project
# Usage:  bash setup.sh

set -e

echo ""
echo "=============================================="
echo "  Smart Surveillance System — Setup"
echo "=============================================="
echo ""

# ── 1. Python check ────────────────────────────────────────────────────────────
PY=$(python3 --version 2>&1 | awk '{print $2}')
echo ">> Python version: $PY"
MAJOR=$(echo $PY | cut -d. -f1)
MINOR=$(echo $PY | cut -d. -f2)
if [ "$MAJOR" -lt 3 ] || [ "$MINOR" -lt 10 ]; then
  echo "ERROR: Python 3.10+ is required. Please upgrade Python."
  exit 1
fi

# ── 2. Virtual environment ──────────────────────────────────────────────────────
if [ ! -d "venv" ]; then
  echo ">> Creating virtual environment ..."
  python3 -m venv venv
fi

echo ">> Activating virtual environment ..."
source venv/bin/activate

# ── 3. Upgrade pip ─────────────────────────────────────────────────────────────
pip install --upgrade pip --quiet

# ── 4. Install PyTorch (CUDA 12.1) ────────────────────────────────────────────
echo ""
echo ">> Installing PyTorch with CUDA 12.1 support ..."
echo "   (If you have a different CUDA version, edit this script)"
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121 --quiet

# ── 5. Install project requirements ───────────────────────────────────────────
echo ""
echo ">> Installing project requirements ..."
pip install -r requirements.txt --quiet

# ── 6. Create required directories ────────────────────────────────────────────
echo ""
echo ">> Creating directories ..."
mkdir -p recordings logs models

# ── 7. Run dependency check ────────────────────────────────────────────────────
echo ""
echo ">> Running system check ..."
python test_system.py

echo ""
echo "=============================================="
echo "  Setup complete!"
echo ""
echo "  To start the system:"
echo "    source venv/bin/activate"
echo "    python main.py"
echo ""
echo "  Then open:  http://localhost:8000"
echo "=============================================="
