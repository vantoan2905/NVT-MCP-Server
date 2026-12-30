"""Command-line entry point for nvt-mcp-server and python -m nvt_mcp."""

import asyncio
import sys

from .server import NvtMcpServer
from .settings import Settings


def main() -> int:
    """Validate configuration before starting the selected MCP transport."""
    try:
        settings = Settings.from_env()
        if not settings.is_http and not settings.api_token:
            raise ValueError(
                "set NVT_API_TOKEN for stdio, or use NVT_MCP_TRANSPORT=streamable-http"
            )
        server = NvtMcpServer(settings)
    except ValueError as exc:
        print(f"nvt-mcp-server: {exc}", file=sys.stderr)
        return 2

    asyncio.run(server.run())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
