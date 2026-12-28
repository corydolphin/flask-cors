"""Runtime controls for the typed resources accepted by CORS."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import pytest
from flask import Flask

from flask_cors import CORS
from flask_cors.core import ACL_ORIGIN

if TYPE_CHECKING:
    from flask_cors.core import ResourceSpec


def _make_app(resources: ResourceSpec) -> Flask:
    app = Flask(__name__)
    CORS(app, resources=resources, origins="https://allowed.example")

    @app.route("/plain")
    @app.route("/pattern/alpha")
    @app.route("/outside")
    def index() -> str:
        return "ok"

    return app


@pytest.mark.parametrize(
    ("resources", "expected"),
    [
        (["/plain"], {"/plain"}),
        ([re.compile(r"^/pattern/[^/]+$")], {"/pattern/alpha"}),
        (["/plain", re.compile(r"^/pattern/[^/]+$")], {"/plain", "/pattern/alpha"}),
        (("/plain",), {"/plain"}),
    ],
)
def test_resource_sequences_do_not_expand_path_or_origin_access(resources, expected):
    client = _make_app(resources).test_client()
    for path in ("/plain", "/pattern/alpha", "/outside"):
        allowed = client.get(path, headers={"Origin": "https://allowed.example"})
        expected_origin = "https://allowed.example" if path in expected else None
        assert allowed.headers.get(ACL_ORIGIN) == expected_origin
        denied = client.get(path, headers={"Origin": "https://denied.example"})
        assert ACL_ORIGIN not in denied.headers


@pytest.mark.parametrize(
    ("resources", "path"),
    [
        ({"/plain": {"origins": "https://literal.example"}}, "/plain"),
        ({re.compile(r"^/pattern/[^/]+$"): {"origins": "https://literal.example"}}, "/pattern/alpha"),
    ],
)
def test_resource_dicts_preserve_per_path_options(resources, path):
    client = _make_app(resources).test_client()
    allowed = client.get(path, headers={"Origin": "https://literal.example"})
    assert allowed.headers.get(ACL_ORIGIN) == "https://literal.example"
    denied = client.get(path, headers={"Origin": "https://allowed.example"})
    assert ACL_ORIGIN not in denied.headers
    outside = client.get("/outside", headers={"Origin": "https://literal.example"})
    assert ACL_ORIGIN not in outside.headers


def test_mixed_resource_dict_preserves_literal_precedence():
    resources = {
        re.compile(r"^/.*$"): {"origins": "https://regex.example"},
        "/plain": {"origins": "https://literal.example"},
    }
    client = _make_app(resources).test_client()
    literal = client.get("/plain", headers={"Origin": "https://literal.example"})
    assert literal.headers.get(ACL_ORIGIN) == "https://literal.example"
    denied = client.get("/plain", headers={"Origin": "https://regex.example"})
    assert ACL_ORIGIN not in denied.headers
    regex = client.get("/pattern/alpha", headers={"Origin": "https://regex.example"})
    assert regex.headers.get(ACL_ORIGIN) == "https://regex.example"
