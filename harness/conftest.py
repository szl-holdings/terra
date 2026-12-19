"""
PROVABLE VERTICALS ΓÇö Harness Skeleton (LAP189 / LAP215)
Scoped claims: this harness proves only the invariants it executes, for the
input classes and endpoints configured below. Untested properties, unconfigured
endpoints, and production behavior remain unproven. This template is
propose-only and does not claim certification of any vertical engine.

All simulated runs MUST emit receipts labeled SYNTHETIC.
"""

from __future__ import annotations

import hashlib
import json
import os
import socket
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest

HARNESS_VERSION = "0.1.0-skeleton"
RECEIPT_SCHEMA = "sentra.receipt.v1"
SYNTHETIC_LABEL = "SYNTHETIC"


@dataclass(frozen=True)
class VerticalConfig:
    name: str
    base_url: str
    endpoints: dict[str, dict[str, Any]]
    request_timeout_seconds: float = 5.0
    max_response_bytes: int = 1_000_000
    max_response_time_seconds: float = 2.0
    max_input_bytes: int = 64_000
    replay_runs: int = 2
    synthetic: bool = True
    auth_token: str | None = None

    # TODO(VERTICAL): add bounded domain configuration here, e.g. Terra's
    # allowed property fields or Finance's permitted synthetic portfolios.


DEFAULT_CONFIG = VerticalConfig(
    name=os.getenv("VERTICAL_NAME", "template"),
    base_url=os.getenv("VERTICAL_BASE_URL", "http://127.0.0.1:8000"),
    endpoints={
        # TODO(VERTICAL): replace with declared endpoint contracts.
        # Example:
        # "/v1/example": {
        #     "method": "POST",
        #     "request_schema": {...},
        #     "response_schema": {...},
        #     "valid_payloads": [{...}],
        # }
    },
    max_response_bytes=int(os.getenv("MAX_RESPONSE_BYTES", "1000000")),
    max_response_time_seconds=float(os.getenv("MAX_RESPONSE_TIME_SECONDS", "2")),
    max_input_bytes=int(os.getenv("MAX_INPUT_BYTES", "64000")),
    replay_runs=int(os.getenv("REPLAY_RUNS", "2")),
    synthetic=os.getenv("SYNTHETIC_RUN", "true").lower() == "true",
    auth_token=os.getenv("VERTICAL_TEST_TOKEN"),
)


@pytest.fixture(scope="session")
def config() -\u003e VerticalConfig:
    return DEFAULT_CONFIG


@pytest.fixture(scope="session")
def run_id() -\u003e str:
    return os.getenv("HARNESS_RUN_ID", f"run-{uuid.uuid4()}")


@pytest.fixture(scope="session")
def client(config: VerticalConfig) -\u003e httpx.Client:
    headers = {"X-Harness-Run": SYNTHETIC_LABEL if config.synthetic else "LIVE"}
    if config.auth_token:
        headers["Authorization"] = f"Bearer {config.auth_token}"
    with httpx.Client(
        base_url=config.base_url,
        timeout=config.request_timeout_seconds,
        headers=headers,
        follow_redirects=False,
    ) as test_client:
        yield test_client


def canonical_json(value: Any) -\u003e str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def payload_hash(value: Any) -\u003e str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


@dataclass
class UnifiedReceipt:
    vertical: str
    run_id: str
    test_id: str
    endpoint: str | None
    status: str
    synthetic_label: str
    request_hash: str
    response_hash: str | None
    invariant_results: dict[str, str] = field(default_factory=dict)
    emitted_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    schema: str = RECEIPT_SCHEMA
    harness_version: str = HARNESS_VERSION
    host: str = field(default_factory=socket.gethostname)


class ReceiptEmitter:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

    def emit(self, receipt: UnifiedReceipt) -\u003e Path:
        path = self.output_dir / f"{receipt.run_id}.jsonl"
        with path.open("a", encoding="utf-8") as stream:
            stream.write(canonical_json(asdict(receipt)) + "\
")
        return path


@pytest.fixture(scope="session")
def receipt_emitter() -\u003e ReceiptEmitter:
    output_dir = Path(os.getenv("RECEIPT_DIR", ".harness/receipts"))
    return ReceiptEmitter(output_dir)


@pytest.fixture
def emit_receipt(config: VerticalConfig, run_id: str, receipt_emitter: ReceiptEmitter, request):
    def _emit(
        *,
        endpoint: str | None,
        request_body: Any,
        response_body: Any = None,
        status: str = "PASS",
        invariants: dict[str, str] | None = None,
    ) -\u003e Path:
        # TODO(SECURITY): redact secrets and vertical-specific sensitive fields
        # before hashing if raw values must never enter test process memory/logs.
        return receipt_emitter.emit(
            UnifiedReceipt(
                vertical=config.name,
                run_id=run_id,
                test_id=request.node.nodeid,
                endpoint=endpoint,
                status=status,
                synthetic_label=SYNTHETIC_LABEL if config.synthetic else "LIVE",
                request_hash=payload_hash(request_body),
                response_hash=payload_hash(response_body) if response_body is not None else None,
                invariant_results=invariants or {},
            )
        )

    return _emit


def bounded_response(response: httpx.Response, config: VerticalConfig) -\u003e None:
    assert len(response.content) \u003c= config.max_response_bytes
    assert response.elapsed.total_seconds() \u003c= config.max_response_time_seconds


def request_endpoint(
    client: httpx.Client,
    config: VerticalConfig,
    endpoint: str,
    payload: Any,
) -\u003e httpx.Response:
    contract = config.endpoints[endpoint]
    method = contract.get("method", "POST").upper()
    # TODO(VERTICAL): add explicit support for GET params or multipart requests
    # if required; do not silently coerce unsupported endpoint styles.
    assert method in {"POST", "PUT", "PATCH"}, f"Unsupported skeleton method: {method}"
    return client.request(method, endpoint, json=payload)