import os
from pathlib import Path


DEFAULT_DATA_DIR = Path(os.getenv("LIBRECHAT_DATA_DIR") or "data").expanduser()
