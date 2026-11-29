"""Export the versioned OpenAPI schema consumed by TheHouse Backend.

Manual/offline utility: it builds the app with test settings and writes the exact
``app.openapi()`` payload to ``docs/contracts/openapi.json``. CI never calls it; the
contract test compares the committed file with the live schema instead.
"""

from __future__ import annotations

import json
from pathlib import Path

from thehouse_genai.api.app import create_app
from thehouse_genai.infrastructure.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT = REPO_ROOT / "docs" / "contracts" / "openapi.json"


def main() -> None:
    """Write the schema with stable formatting for byte-for-byte comparisons."""

    # `_env_file` is a pydantic-settings private keyword, not a model field.
    app = create_app(Settings(app_env="test", _env_file=None))  # type: ignore[call-arg]
    schema = app.openapi()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(schema, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
