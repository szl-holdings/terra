"""
Five invariant stubs for property-based testing.
Scoped claims: passing tests demonstrate only the asserted invariants over the
generated/configured input classes. They do not prove completeness, production
safety, factual correctness of external data, or absence of all fabrication.

All examples in this skeleton are SYNTHETIC unless explicitly configured LIVE.
"""

from __future__ import annotations

import math
from typing import Any

import hypothesis.strategies as st
from hypothesis import HealthCheck, assume, given, settings

from conftest import (
    VerticalConfig,
    bounded_response,
    request_endpoint,
)


@st.composite
def synthetic_payloads(draw: st.DrawFn) -\u003e dict[str, Any]:
    # TODO(VERTICAL): replace this generic strategy with valid domain payloads,
    # including realistic ranges and explicit provenance/truth-label fields.
    return {
        "synthetic": True,
        "query": draw(st.text(max_size=128)),
        "value": draw(st.integers(min_value=-1_000_000, max_value=1_000_000)),
    }


def endpoint_names(config: VerticalConfig) -\u003e list[str]:
    names = sorted(config.endpoints)
    if not names:
        # Deliberately fail closed when no vertical contract has been configured.
        raise AssertionError("No endpoints configured; harness cannot make claims.")
    return names


def decode_json_object(response) -\u003e dict[str, Any]:
    assert response.headers.get("content-type", "").lower().startswith("application/json")
    body = response.json()
    assert isinstance(body, dict)
    return body


def contains_finite_numbers_only(value: Any) -\u003e bool:
    # TODO(VERTICAL): extend to domain-specific bound checks.
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(contains_finite_numbers_only(item) for item in value.values())
    if isinstance(value, list):
        return all(contains_finite_numbers_only(item) for item in value)
    return True


def assert_honest_truth_labels(body: dict[str, Any], payload: dict[str, Any]) -\u003e None:
    # TODO(VERTICAL): define the required truth-label/provenance schema and the
    # exact label vocabulary (e.g. OBSERVED, DERIVED, ESTIMATED, SYNTHETIC,
    # UNKNOWN). Never infer truthfulness merely from a label's presence.
    if payload.get("synthetic") is True:
        assert body.get("synthetic") is True or body.get("truth_label") == "SYNTHETIC"


def assert_no_fabricated_data(body: dict[str, Any], payload: dict[str, Any]) -\u003e None:
    # TODO(VERTICAL): implement a real provenance check. For every returned
    # factual datum, require a supplied input, an allowlisted synthetic fixture,
    # or a declared derivation. A placeholder assertion would overstate proof.
    raise NotImplementedError(
        "Vertical-specific no-fabricated-data invariant must be implemented."
    )


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(payload=synthetic_payloads())
def test_invariant_1_bounded_responses(client, config, emit_receipt, payload):
    endpoint = endpoint_names(config)[0]
    response = request_endpoint(client, config, endpoint, payload)
    bounded_response(response, config)
    emit_receipt(
        endpoint=endpoint,
        request_body=payload,
        response_body=response.text,
        invariants={"bounded_response": "PASS"},
    )


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(payload=synthetic_payloads())
def test_invariant_2_honest_truth_labels(client, config, emit_receipt, payload):
    endpoint = endpoint_names(config)[0]
    response = request_endpoint(client, config, endpoint, payload)
    bounded_response(response, config)
    assert response.status_code == 200
    body = decode_json_object(response)
    assert_honest_truth_labels(body, payload)
    emit_receipt(
        endpoint=endpoint,
        request_body=payload,
        response_body=body,
        invariants={"honest_truth_labels": "PASS"},
    )


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(payload=synthetic_payloads())
def test_invariant_3_no_fabricated_data(client, config, emit_receipt, payload):
    endpoint = endpoint_names(config)[0]
    response = request_endpoint(client, config, endpoint, payload)
    bounded_response(response, config)
    assert response.status_code == 200
    body = decode_json_object(response)
    assert_no_fabricated_data(body, payload)
    emit_receipt(
        endpoint=endpoint,
        request_body=payload,
        response_body=body,
        invariants={"no_fabricated_data": "PASS"},
    )


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(payload=synthetic_payloads())
def test_invariant_4_receipt_emission(client, config, emit_receipt, payload):
    endpoint = endpoint_names(config)[0]
    response = request_endpoint(client, config, endpoint, payload)
    bounded_response(response, config)
    body = decode_json_object(response)
    # TODO(VERTICAL): validate the service-issued receipt against the unified
    # receipt schema and correlate it with the request. This harness-side
    # receipt alone does not prove that the service emitted its own receipt.
    assert "receipt" in body or "receipt_id" in body
    emit_receipt(
        endpoint=endpoint,
        request_body=payload,
        response_body=body,
        invariants={"receipt_emission": "PASS"},
    )


@settings(max_examples=25, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    payload=st.one_of(
        st.none(),
        st.integers(),
        st.lists(st.text(max_size=32), max_size=16),
        st.dictionaries(st.text(max_size=16), st.text(max_size=64), max_size=16),
    )
)
def test_invariant_5_fail_closed_on_malformed_input(client, config, emit_receipt, payload):
    assume(payload != {})
    endpoint = endpoint_names(config)[0]
    response = request_endpoint(client, config, endpoint, payload)
    bounded_response(response, config)
    assert 400 \u003c= response.status_code \u003c 500
    # Fail closed means no success-shaped payload or domain result on rejection.
    # TODO(VERTICAL): require the vertical's structured error code and assert
    # that no partial domain artifact/receipt-of-success was produced.
    body = decode_json_object(response)
    assert body.get("status") != "success"
    emit_receipt(
        endpoint=endpoint,
        request_body=payload,
        response_body=body,
        invariants={"fail_closed_malformed": "PASS"},
    )