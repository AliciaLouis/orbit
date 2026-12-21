"""OWNER: Member 1. Entry point: starts the MCP server over stdio."""
from .features.mcp_server.server import create_server


def main() -> None:
    create_server().run()


if __name__ == "__main__":
    main()
