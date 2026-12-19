"""
PROVABLE VERTICALS - Harness Skeleton (LAP189 / LAP215)
Scoped claims: this harness proves only the invariants it executes, for the
input classes and endpoints configured. Untested properties remain unproven.
All simulated runs emit receipts labeled SYNTHETIC.
"""
from __future__ import annotations
from conftest import VerticalConfig, request_endpoint


def validate_schema_subset(instance, schema, path="$"):
    """Dependency-light structural checks; NOT full JSON Schema validation."""
    if not isinstance(schema, dict):
        return
    if "required" in schema and isinstance(instance, dict):
        for key in schema["required"]:
            assert key in instance, f"{path}: missing required key {key!r}"
    if "properties" in schema and isinstance(instance, dict):
        for key, sub in schema["properties"].items():
            if key in instance:
                validate_schema_subset(instance[key], sub, f"{path}.{key}")
    if "type" in schema:
        t = schema["type"]
        checks = {"object": dict, "array": list, "string": str, "integer": int, "number": (int, float), "boolean": bool}
        if t in checks:
            assert isinstance(instance, checks[t]), f"{path}: expected {t}, got {type(instance).__name__}"


def test_endpoint_contracts(config: VerticalConfig):
    """Every configured endpoint must satisfy its declared response schema."""
    for endpoint, spec in config.endpoints.items():
        for payload in spec.get("valid_payloads", []):
            status, body = request_endpoint(config, endpoint, spec.get("method", "POST"), payload)
            assert 200 <= status < 300, f"{endpoint}: unexpected status {status}"
            if "response_schema" in spec:
                validate_schema_subset(body, spec["response_schema"], f"{endpoint}.response")
