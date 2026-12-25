"""MCP server definition: tools and resources for VGameKit documentation."""

from __future__ import annotations

import json
import logging
from typing import Any

import mcp.types as types
from mcp import MCPError
from mcp.server import Server, ServerRequestContext

from vgamekit_mcp.docs import (
    DATA_DIR,
    DocMeta,
    load_all_docs,
    load_doc_content,
)

logger = logging.getLogger(__name__)

# Lazy imports — loaded only when semantic search is first used
_search_module: Any = None
_docs_cache: list[DocMeta] | None = None


def _get_docs() -> list[DocMeta]:
    global _docs_cache
    if _docs_cache is None:
        _docs_cache = load_all_docs()
    return _docs_cache


def _get_search():
    global _search_module
    if _search_module is None:
        from vgamekit_mcp import search as _s
        _search_module = _s
    return _search_module


def _load_known_bugs() -> list[dict]:
    path = DATA_DIR / "known_bugs.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def _doc_to_dict(doc: DocMeta) -> dict:
    return {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "category": doc.category,
        "summary": doc.summary,
        "uri": f"vgamekit://docs/{doc.doc_id}",
    }


def _tool_definitions() -> list[types.Tool]:
    return [
        types.Tool(
            name="list_docs",
            description=(
                "List all available VGameKit documentation pages. "
                "Optionally filter by Diátaxis category."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": (
                            "Filter by category: "
                            "'tutorial' | 'how-to' | 'reference' | 'explanation' | 'home'"
                        ),
                    }
                },
            },
        ),
        types.Tool(
            name="get_doc",
            description=(
                "Retrieve the full markdown content of a specific VGameKit documentation page. "
                "Accepts the doc_id (e.g. 'reference/api/app-manager') or a short slug "
                "(e.g. 'app-manager')."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "doc_id": {
                        "type": "string",
                        "description": "The doc identifier or short slug.",
                    }
                },
                "required": ["doc_id"],
            },
        ),
        types.Tool(
            name="search_docs",
            description=(
                "Semantically search VGameKit documentation using natural language. "
                "Returns the most relevant documentation chunks. "
                "Example queries: 'how do I register a service', "
                "'cancellation token patterns', 'open a menu'."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Natural language question or keywords.",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results to return (default 5).",
                        "default": 5,
                    },
                    "category": {
                        "type": "string",
                        "description": (
                            "Optional category filter: "
                            "'tutorial' | 'how-to' | 'reference' | 'explanation'"
                        ),
                    },
                },
                "required": ["query"],
            },
        ),
        types.Tool(
            name="search_code_patterns",
            description=(
                "Find canonical VGameKit C# code patterns for a specific task. "
                "Searches only code blocks extracted from documentation. "
                "Example tasks: 'register a singleton service', "
                "'create a process flow', 'subscribe to an event'."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "What you want to do in C#.",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Number of results to return (default 3).",
                        "default": 3,
                    },
                },
                "required": ["task"],
            },
        ),
        types.Tool(
            name="get_known_bugs",
            description=(
                "Return the list of known bugs and anti-patterns in VGameKit. "
                "Useful during code review and code generation to avoid propagating known issues."
            ),
            input_schema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


# ──────────────────────────────────────────────
# RESOURCES (mcp >= 2: on_* handlers returning result models)
# ──────────────────────────────────────────────


async def _handle_list_resources(
    ctx: ServerRequestContext,
    params: types.PaginatedRequestParams | None,
) -> types.ListResourcesResult:
    docs = _get_docs()
    return types.ListResourcesResult(
        resources=[
            types.Resource(
                uri=f"vgamekit://docs/{doc.doc_id}",
                name=doc.title,
                description=doc.summary or doc.category,
                mime_type="text/markdown",
            )
            for doc in docs
        ]
    )


async def _handle_read_resource(
    ctx: ServerRequestContext,
    params: types.ReadResourceRequestParams,
) -> types.ReadResourceResult:
    uri = params.uri
    # uri format: vgamekit://docs/{doc_id}
    prefix = "vgamekit://docs/"
    if not uri.startswith(prefix):
        raise MCPError(types.INVALID_PARAMS, f"Unknown URI: {uri}")
    doc_id = uri[len(prefix):]
    content = load_doc_content(doc_id)
    if content is None:
        raise MCPError(types.INVALID_PARAMS, f"Doc not found: {doc_id}")
    return types.ReadResourceResult(
        contents=[
            types.TextResourceContents(
                uri=uri,
                mime_type="text/markdown",
                text=content,
            )
        ]
    )


# ──────────────────────────────────────────────
# TOOLS (mcp >= 2: on_* handlers returning result models)
# ──────────────────────────────────────────────


async def _handle_list_tools(
    ctx: ServerRequestContext,
    params: types.PaginatedRequestParams | None,
) -> types.ListToolsResult:
    return types.ListToolsResult(tools=_tool_definitions())


async def _handle_call_tool(
    ctx: ServerRequestContext,
    params: types.CallToolRequestParams,
) -> types.CallToolResult:
    name = params.name
    arguments = params.arguments or {}
    try:
        if name == "list_docs":
            content = await _tool_list_docs(arguments)
        elif name == "get_doc":
            content = await _tool_get_doc(arguments)
        elif name == "search_docs":
            content = await _tool_search_docs(arguments)
        elif name == "search_code_patterns":
            content = await _tool_search_code_patterns(arguments)
        elif name == "get_known_bugs":
            content = await _tool_get_known_bugs()
        else:
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=f"Unknown tool: {name}")],
                is_error=True,
            )
    except Exception as exc:  # tool failures stay LLM-visible as error results (v1 behaviour)
        logger.exception("tool '%s' failed", name)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=str(exc))],
            is_error=True,
        )
    return types.CallToolResult(content=content)


def create_server() -> Server:
    return Server(
        "vgamekit-mcp",
        on_list_resources=_handle_list_resources,
        on_read_resource=_handle_read_resource,
        on_list_tools=_handle_list_tools,
        on_call_tool=_handle_call_tool,
    )


# ──────────────────────────────────────────────
# TOOL HANDLERS
# ──────────────────────────────────────────────

async def _tool_list_docs(args: dict) -> list[types.TextContent]:
    docs = _get_docs()
    category_filter = args.get("category")
    if category_filter:
        docs = [d for d in docs if d.category == category_filter]
    result = [_doc_to_dict(d) for d in docs]
    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]


async def _tool_get_doc(args: dict) -> list[types.TextContent]:
    doc_id: str = args["doc_id"]
    content = load_doc_content(doc_id)

    # If not found by doc_id, try slug match via metadata
    if content is None:
        docs = _get_docs()
        slug = doc_id.split("/")[-1]
        matches = [d for d in docs if d.doc_id.split("/")[-1] == slug]
        if matches:
            doc_id = matches[0].doc_id
            content = load_doc_content(doc_id)

    if content is None:
        available = [d.doc_id for d in _get_docs()]
        return [types.TextContent(
            type="text",
            text=json.dumps({
                "error": f"Doc '{doc_id}' not found.",
                "available_doc_ids": available,
            }, indent=2),
        )]

    # Find metadata for related docs
    docs = _get_docs()
    meta = next((d for d in docs if d.doc_id == doc_id), None)

    result = {
        "doc_id": doc_id,
        "title": meta.title if meta else doc_id,
        "category": meta.category if meta else "unknown",
        "uri": f"vgamekit://docs/{doc_id}",
        "related": meta.related if meta else [],
        "content": content,
    }
    return [types.TextContent(type="text", text=json.dumps(result, indent=2))]


async def _tool_search_docs(args: dict) -> list[types.TextContent]:
    query: str = args["query"]
    top_k: int = int(args.get("top_k", 5))
    category: str | None = args.get("category")

    search = _get_search()
    results = search.search_docs(query, top_k=top_k, category=category)
    return [types.TextContent(type="text", text=json.dumps(results, indent=2))]


async def _tool_search_code_patterns(args: dict) -> list[types.TextContent]:
    task: str = args["task"]
    top_k: int = int(args.get("top_k", 3))

    search = _get_search()
    results = search.search_code(task, top_k=top_k)
    return [types.TextContent(type="text", text=json.dumps(results, indent=2))]


async def _tool_get_known_bugs() -> list[types.TextContent]:
    bugs = _load_known_bugs()
    return [types.TextContent(type="text", text=json.dumps(bugs, indent=2))]
