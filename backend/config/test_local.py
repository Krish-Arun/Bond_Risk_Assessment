"""Test-only settings for the isolated cluster created by local_db.py."""

from .settings import *  # noqa: F403
from .settings import DATABASES, BASE_DIR

db = DATABASES["default"]
if (db["HOST"], db["PORT"], db["NAME"]) != ("127.0.0.1", "55432", "bond_dashboard"):
    raise RuntimeError("Requires the isolated local cluster")
db.update(
    USER="local_admin", PASSWORD=(BASE_DIR.parent / ".local/admin-password").read_text()
)
