from collections.abc import Generator
from typing import Any

from dify_plugin import Tool
from dify_plugin.entities.tool import ToolInvokeMessage

from orbid_legal_client import (
    BenchmarkError,
    get_country_legal_benchmark,
    render_country_summary,
)


class GetCountryLegalBenchmarkTool(Tool):
    def _invoke(self, tool_parameters: dict[str, Any]) -> Generator[ToolInvokeMessage, None, None]:
        country = tool_parameters.get("country", "")
        try:
            result = get_country_legal_benchmark(str(country))
        except (ValueError, BenchmarkError) as error:
            raise ValueError(str(error)) from None

        yield self.create_json_message(result)
        yield self.create_text_message(render_country_summary(result))
