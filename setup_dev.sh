#!/bin/bash
# Development Environment Setup Script

echo "🚀 Metadata Intelligence - Dev Environment Setup"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "✅ Activating virtual environment..."
source venv/bin/activate

# Verify Python version
echo ""
echo "📊 Environment Info:"
echo "  Python: $(python --version)"
echo "  Pip: $(pip --version | cut -d' ' -f1-2)"
echo "  Location: $(which python)"

# Check if packages are installed
if ! python -c "import sqlglot" 2>/dev/null; then
    echo ""
    echo "📦 Installing dependencies..."
    pip install -r requirements.txt
else
    echo "  Dependencies: ✅ Installed"
fi

echo ""
echo "✅ Development environment ready!"
echo ""
echo "Quick Commands:"
echo "  python test_parser.py          # Run demo"
echo "  pytest tests/                  # Run tests (when we write them)"
echo "  black src/                     # Format code"
echo "  mypy src/                      # Type check"
echo ""
echo "Next Steps:"
echo "  1. Run: python test_parser.py"
echo "  2. Read: cat README.md"
echo "  3. Build: Graph storage module"
echo ""
