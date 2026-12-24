# MCP Client Setup

Freefall exposes an MCP server (`freefall mcp`) so external coding agents and desktop apps can observe the screen, ask questions, and run tasks through Freefall's safety gate.

## Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "freefall": {
      "command": "freefall",
      "args": ["mcp"]
    }
  }
}
```

## Cursor / Windsurf / VS Code

Add to your workspace or user MCP config (`mcp.json`):

```json
{
  "mcpServers": {
    "freefall": {
      "command": "freefall",
      "args": ["mcp"]
    }
  }
}
```

## Streamable HTTP (Local Token Auth)

For HTTP-based MCP clients, set a 32+ character random token and start the HTTP transport:

```bash
export FREEFALL_MCP_TOKEN="$(openssl rand -hex 24)"
freefall mcp --transport streamable-http
```

Clients must send `Authorization: Bearer <FREEFALL_MCP_TOKEN>`.
