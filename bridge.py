"""Integration boundary. Only shipped public articles and synthetic payloads."""

from hashlib import sha256
from hmac import compare_digest
import json
from pathlib import Path
import re
from typing import Literal

CATALOG = json.loads(
    (Path(__file__).parent / "docs/catalog.js")
    .read_text(encoding="utf-8")
    .removeprefix("const catalog = ")
    .strip()
    .removesuffix(";")
)
GUIDES = {
    key: dict(id=key, title=title, solution=body)
    for key, title, _, body in CATALOG["articles"]
}
PREFIX = "/api/v1/"
Target = Literal["jira", "servicenow"]


def list_guides() -> list[dict[str, str]]:
    """List public guide identifiers and Finnish titles."""
    return [dict(id=k, title=v["title"]) for k, v in GUIDES.items()]


def read_guide(guide_id: str) -> dict[str, str]:
    """Read one bundled public guide, for example KB-005."""
    if not isinstance(guide_id, str) or guide_id not in GUIDES:
        raise ValueError("Unknown public guide")
    return GUIDES[guide_id].copy()


def simulate(target: Target, guide_id: str) -> dict:
    """Preview a synthetic mapping. No live tickets, writes or outbound requests."""
    title = "[DEMO] " + read_guide(guide_id)["title"]
    if target == "jira":
        payload = {
            "fields": {
                "project": {"key": "DEMO"},
                "summary": title,
                "issuetype": {"name": "Task"},
            }
        }
    elif target == "servicenow":
        payload = {
            "short_description": title,
            "category": "inquiry",
            "impact": "3",
            "urgency": "3",
        }
    else:
        raise ValueError("Unknown target")
    return dict(
        target=target, simulation=True, sent=False, guide_id=guide_id, payload=payload
    )


def specification():
    def operation(name, schema):
        return {
            "operationId": name,
            "responses": {
                "200": {
                    "description": "OK",
                    "content": {"application/json": {"schema": schema}},
                },
                **{
                    k: {"description": v}
                    for k, v in [
                        ("400", "Invalid input"),
                        ("401", "Bearer token required"),
                        ("404", "Not found"),
                    ]
                },
            },
        }

    key = {"type": "string", "enum": list(GUIDES)}
    target = {"type": "string", "enum": ["jira", "servicenow"]}

    def obj(**fields):
        return {
            "type": "object",
            "properties": fields,
            "required": list(fields),
            "additionalProperties": False,
        }

    string = {"type": "string"}
    listing = operation(
        "listGuides", {"type": "array", "items": obj(id=key, title=string)}
    )
    guide = operation("readGuide", obj(id=key, title=string, solution=string))
    guide["parameters"] = [dict(name="id", **{"in": "path"}, required=True, schema=key)]
    preview = operation(
        "simulate",
        obj(
            target=target,
            guide_id=key,
            simulation={"const": True},
            sent={"const": False},
            payload={"type": "object"},
        ),
    )
    preview["requestBody"] = {
        "required": True,
        "content": {"application/json": {"schema": obj(target=target, guide_id=key)}},
    }
    return {
        "openapi": "3.1.0",
        "info": {"title": "IT Support Assistant · Julkiset ohjeet", "version": "1.0.0"},
        "servers": [{"url": "/api/v1"}],
        "components": {
            "securitySchemes": {"token": {"type": "http", "scheme": "bearer"}}
        },
        "security": [{"token": []}],
        "paths": {
            "/guides": {"get": listing},
            "/guides/{id}": {"get": guide},
            "/simulations": {"post": preview},
        },
    }


def endpoint(env, digest, reply):
    if not digest:
        return reply("404 Not Found")
    header = env.get("HTTP_AUTHORIZATION", "")
    if not re.fullmatch(r"Bearer [A-Za-z0-9_-]{32,128}", header) or not compare_digest(
        sha256(header[7:].encode()).hexdigest(), digest
    ):
        return reply("401 Unauthorized", extra=[("WWW-Authenticate", "Bearer")])
    path = env["PATH_INFO"].removeprefix(PREFIX)
    method = env["REQUEST_METHOD"]
    if method == "GET":
        if path == "openapi.json":
            return reply("200 OK", specification())
        if path == "guides":
            return reply("200 OK", list_guides())
        if path.startswith("guides/") and path[7:] in GUIDES:
            return reply("200 OK", read_guide(path[7:]))
    if method == "POST" and path == "simulations":
        try:
            size = int(env.get("CONTENT_LENGTH") or "0")
            if (
                not 0 < size <= 512
                or env.get("CONTENT_TYPE", "").split(";")[0] != "application/json"
            ):
                raise ValueError()
            data = json.loads(env["wsgi.input"].read(size))
            if not isinstance(data, dict) or set(data) != {"target", "guide_id"}:
                raise ValueError()
            return reply("200 OK", simulate(**data))
        except (ValueError, TypeError):
            return reply("400 Bad Request")
    return reply("404 Not Found")


if __name__ == "__main__":
    from mcp.server.mcpserver import MCPServer

    from mcp.server.mcpserver.exceptions import ToolError
    from functools import wraps

    def protected(fn):
        @wraps(fn)
        def run(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except ValueError:
                raise ToolError("Invalid public guide or target") from None

        return run

    server = MCPServer("support-public", log_level="WARNING")
    for tool in (list_guides, read_guide, simulate):
        server.tool()(protected(tool))
    server.run(transport="stdio")
