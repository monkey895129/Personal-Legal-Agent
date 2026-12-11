"""
MCP Server entry point for Personal Legal Agent.

Run with:
    python -m legal_agent.mcp.server

Or configured in .claude/settings.json as an MCP server.
"""

from mcp.server.fastmcp import FastMCP

from legal_agent.database.connection import get_engine, init_db
from legal_agent.mcp.tools import case_tools, document_tools, evidence_tools, research_tools


def create_mcp_server() -> FastMCP:
    """Create and configure the MCP server with all registered tools."""
    engine = get_engine()
    init_db(engine)

    mcp = FastMCP("personal-legal-agent")
    case_tools.register(mcp, engine)
    evidence_tools.register(mcp, engine)
    document_tools.register(mcp, engine)
    research_tools.register(mcp)
    return mcp


mcp = create_mcp_server()

if __name__ == "__main__":
    mcp.run()
