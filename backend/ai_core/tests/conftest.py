import sys
import os
from pathlib import Path

# Add the backend directory to sys.path so 'ai_core' is importable
# This file is at backend/ai_core/tests/conftest.py
current_dir = Path(__file__).resolve().parent
ai_core_dir = current_dir.parent
backend_dir = ai_core_dir.parent

sys.path.insert(0, str(backend_dir))
