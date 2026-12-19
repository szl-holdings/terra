"""
PROVABLE VERTICALS - Negative Controls (LAP189 / LAP215)
Every malformed, oversized, or adversarial input must FAIL CLOSED with the
declared error class. No silent acceptance. Scoped claims apply.
"""
from __future__ import annotations
from conftest import VerticalConfig, request_endpoint

MALFORMED_PAYLOADS = [None, "", "{not-json", {"unexpected_field": "x"}, {"field": None}]
OVERSIZED = "A" * 300_000


def _expect_fail_closed(config, endpoint, method, payload):
    status, body = request_endpoint(config, endpoint, method, payload)
    assert status >= 400, f"{endpoint}: malformed input accepted (status {status}) - must fail closed"
    assert isinstance(body, dict), f"{endpoint}: error body must be structured"


def test_malformed_inputs_fail_closed(config: VerticalConfig):
    for endpoint, spec in config.endpoints.items():
        for payload in MALFORMED_PAYLOADS:
            _expect_fail_closed(config, endpoint, spec.get("method", "POST"), payload)


def test_oversized_input_fails_closed(config: VerticalConfig):
    for endpoint, spec in config.endpoints.items():
        _expect_fail_closed(config, endpoint, spec.get("method", "POST"), OVERSIZED)


def test_adversarial_inputs_fail_closed(config: VerticalConfig):
    adversarial = [{"field": "../../etc/passwd"}, {"field": "' OR '1'='1"}, {"field": "<script>"}, {"field": "\u0000"}]
    for endpoint, spec in config.endpoints.items():
        for payload in adversarial:
            _expect_fail_closed(config, endpoint, spec.get("method", "POST"), payload)
