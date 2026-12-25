"""Keep ordinary API tests isolated from any developer database configuration."""

import os

os.environ.setdefault("DATABASE_ENABLED", "false")
