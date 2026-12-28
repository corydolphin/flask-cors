"""Static regression tests for typed resource patterns (#421)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from flask import Blueprint, Flask

from flask_cors import CORS
from flask_cors.core import parse_resources

if TYPE_CHECKING:
    from flask_cors.core import ResourcePattern


def supports_typed_resource_sequences() -> None:
    app = Flask(__name__)
    strings: list[str] = ["/api/*", "/static/*"]
    compiled: list[re.Pattern[str]] = [re.compile(r"/api/.*")]
    mixed: list[ResourcePattern] = ["/static/*", re.compile(r"/api/.*")]
    path_tuple: tuple[str, ...] = ("/api/*", "/static/*")

    CORS(app, resources=strings)
    CORS(app, resources=compiled)
    CORS(app, resources=mixed)
    CORS().init_app(app, resources=path_tuple)
    parse_resources(strings)
    parse_resources(compiled)


def supports_typed_resource_dicts() -> None:
    app = Flask(__name__)
    blueprint = Blueprint("api", __name__)
    strings: dict[str, dict[str, Any]] = {"/api/*": {"origins": "https://example.com"}}
    compiled: dict[re.Pattern[str], dict[str, Any]] = {re.compile(r"/api/.*"): {"origins": "https://example.com"}}
    mixed: dict[ResourcePattern, dict[str, Any]] = {
        "/api/*": {"origins": "https://example.com"},
        re.compile(r"/static/.*"): {"origins": "https://static.example.com"},
    }

    CORS(app, resources=strings)
    CORS().init_app(app, resources=compiled)
    CORS(blueprint, resources=mixed)
    parse_resources(strings)
    parse_resources(compiled)
    parse_resources(mixed)


def rejects_invalid_resource_types() -> None:
    app = Flask(__name__)
    bad_paths: list[int] = [1]
    bad_options: dict[str, int] = {"/api/*": 1}
    bad_keys: dict[int, dict[str, Any]] = {1: {}}

    # Strict mypy's warn_unused_ignores ensures broadening the accepted input
    # shapes does not accidentally permit invalid patterns or option values.
    CORS(app, resources=bad_paths)  # type: ignore[arg-type]
    CORS(app, resources=bad_options)  # type: ignore[arg-type]
    parse_resources(bad_keys)  # type: ignore[arg-type]
