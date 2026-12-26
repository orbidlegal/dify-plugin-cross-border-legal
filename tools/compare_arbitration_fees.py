from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from orbid_legal_client import (
    BenchmarkError,
    compare_arbitration_fees,
    render_arbitration_summary,
)


class CompareArbitrationFeesTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        institutions = tool_parameters.get("institutions")
        try:
            result = compare_arbitration_fees(institutions)
        except (ValueError, BenchmarkError) as error:
            raise ValueError(str(error)) from None

        yield self.create_json_message(result)
        yield self.create_text_message(render_arbitration_summary(result))
