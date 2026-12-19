"""All mutable data lives under BIA_V9_HOME (default: the repository), so code and state can be separated on the Pi."""
import os
from pathlib import Path
CODE = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("BIA_V9_HOME", CODE))
