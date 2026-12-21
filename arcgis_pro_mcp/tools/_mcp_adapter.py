"""Shared MCP boundary adapter for registering ArcGIS Pro tools."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import functools
import inspect
import logging
from typing import Annotated, Any, Callable, Iterable, get_type_hints

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ToolSpec:
    """Declarative registration spec co-locating a tool callable, annotations, and schemas."""

    fn: Callable[..., Any]
    annotations: ToolAnnotations
    request_model: type[BaseModel] | None = None
    output_model: type[BaseModel] | None = None


def format_mcp_error_text(res: dict[str, Any]) -> str:
    """Format a failed tool dictionary into concise, deterministic MCP error text."""
    exec_err = res.get("execution_error")
    exec_err_msg = exec_err.get("error") if isinstance(exec_err, dict) else None

    primary = (
        res.get("error")
        or res.get("message")
        or exec_err_msg
        or res.get("result")
        or "Tool execution failed."
    )
    text = str(primary)

    error_code = res.get("error_code")
    if error_code:
        text = f"[{error_code}] {text}"

    error_type = res.get("error_type")
    if error_type:
        text = f"{text} ({error_type})"

    gp_messages = res.get("geoprocessing_messages")
    if gp_messages:
        if isinstance(gp_messages, (list, tuple)):
            joined = "; ".join(str(m) for m in gp_messages if m)
        else:
            joined = str(gp_messages)
        if joined:
            text = f"{text}\nGeoprocessing messages: {joined}"

    available_layouts = res.get("available_layouts")
    if available_layouts:
        if isinstance(available_layouts, (list, tuple)):
            joined_layouts = ", ".join(str(layout) for layout in available_layouts)
        else:
            joined_layouts = str(available_layouts)
        if joined_layouts:
            text = f"{text}\nAvailable layouts: {joined_layouts}"

    return text


def _bind_request_model_params(
    fn_name: str,
    sig: inspect.Signature,
    resolved_hints: dict[str, Any],
    request_model: type[BaseModel],
) -> tuple[list[inspect.Parameter], dict[str, Any]]:
    """Enrich parameter annotations from a Pydantic request model and assert exact parity."""
    sig_names = set(sig.parameters)
    model_names = set(request_model.model_fields)
    if sig_names != model_names:
        fn_only = sorted(sig_names - model_names)
        model_only = sorted(model_names - sig_names)
        raise ValueError(
            f"Parameter mismatch between tool '{fn_name}' and '{request_model.__name__}': "
            f"fn_only={fn_only}, model_only={model_only}"
        )

    new_params: list[inspect.Parameter] = []
    new_hints: dict[str, Any] = {}
    for param in sig.parameters.values():
        fi = request_model.model_fields[param.name]
        param_required = param.default is inspect.Parameter.empty
        field_required = fi.is_required()
        if param_required != field_required:
            raise ValueError(
                f"Requiredness mismatch for '{fn_name}.{param.name}' vs "
                f"'{request_model.__name__}': fn_required={param_required}, "
                f"model_required={field_required}"
            )
        if not param_required:
            param_default = (
                param.default.value if isinstance(param.default, Enum) else param.default
            )
            field_default_raw = fi.get_default(call_default_factory=True)
            field_default = (
                field_default_raw.value
                if isinstance(field_default_raw, Enum)
                else field_default_raw
            )
            if param_default != field_default:
                raise ValueError(
                    f"Default mismatch for '{fn_name}.{param.name}' vs "
                    f"'{request_model.__name__}': fn_default={param.default!r}, "
                    f"model_default={field_default_raw!r}"
                )

        meta: list[Any] = []
        if fi.description:
            meta.append(Field(description=fi.description))
        meta.extend(fi.metadata)
        ann = Annotated[(fi.annotation, *meta)] if meta else fi.annotation
        new_params.append(param.replace(annotation=ann))
        new_hints[param.name] = ann
    return new_params, new_hints


def register_mcp_tool(
    server: MCPServer,
    fn: Callable[..., Any],
    annotations: ToolAnnotations,
    request_model: type[BaseModel] | None = None,
    output_model: type[BaseModel] | None = None,
) -> None:
    """Register an underlying Dict-returning Python tool function with MCP protocol semantics.

    Preserves the underlying Python function for direct callers (e.g. test_server.py),
    while translating `{"success": False, ...}` responses into MCP `CallToolResult(isError=True)`
    with server-side traceback logging, binding `request_model` metadata into `inputSchema`,
    and emitting `outputSchema` only when `output_model` is provided.
    """

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        res = fn(*args, **kwargs)
        if isinstance(res, dict) and res.get("success") is False:
            tb = res.get("traceback")
            if tb:
                logger.warning("Tool %s failed:\n%s", fn.__name__, tb)
            text = format_mcp_error_text(res)
            return CallToolResult(
                content=[TextContent(type="text", text=text)],
                isError=True,
            )
        return res

    try:
        resolved_hints = get_type_hints(fn)
    except Exception as exc:
        logger.debug("Falling back to raw __annotations__ for %s: %s", fn.__name__, exc)
        resolved_hints = dict(getattr(fn, "__annotations__", {}))

    sig = inspect.signature(fn)
    if request_model is not None:
        resolved_params, param_hints = _bind_request_model_params(
            fn.__name__, sig, resolved_hints, request_model
        )
        resolved_hints = {**resolved_hints, **param_hints}
    else:
        resolved_params = [
            param.replace(annotation=resolved_hints.get(param.name, param.annotation))
            for param in sig.parameters.values()
        ]

    return_annotation = output_model if output_model is not None else Any

    wrapper.__annotations__ = {
        **resolved_hints,
        "return": return_annotation,
    }
    wrapper.__signature__ = sig.replace(
        parameters=resolved_params,
        return_annotation=return_annotation,
    )

    server.add_tool(
        wrapper,
        annotations=annotations,
        structured_output=(output_model is not None),
    )


def register_tool_specs(server: MCPServer, specs: Iterable[ToolSpec]) -> None:
    """Register a sequence of ToolSpec definitions with an MCPServer."""
    for spec in specs:
        register_mcp_tool(
            server,
            spec.fn,
            annotations=spec.annotations,
            request_model=spec.request_model,
            output_model=spec.output_model,
        )
