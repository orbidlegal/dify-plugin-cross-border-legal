from typing import Any

from dify_plugin import ToolProvider


class OrbidLegalProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        # Read-only public JSON endpoint; no API key or user credentials required.
        return None
