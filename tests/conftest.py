import pathlib
import sys

# Add the project root (the folder that contains `src/`) to PYTHONPATH
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
