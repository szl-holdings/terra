"""
PROVABLE VERTICALS - Replay-Hash Gate (LAP189 / LAP215)
Identical inputs must produce identical hash-chained outputs. Divergence FAILs.
Scoped claims: determinism is proven only for the configured replays.
"""
from __future__ import annotations
import hashlib
import json
from conftest import VerticalConfig, request_endpoint


def _chain_hash(parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()


def test_replay_determinism(config: VerticalConfig):
    """Identical requests replayed must yield identical chained hashes."""
    for endpoint, spec in config.endpoints.items():
        for payload in spec.get("valid_payloads", []):
            method = spec.get("method", "POST")
            hashes = []
            for _ in range(config.replay_runs):
                status, body = request_endpoint(config, endpoint, method, payload)
                hashes.append(_chain_hash([status, body]))
            assert len(set(hashes)) == 1, f"{endpoint}: replay divergence - engine not deterministic for the tested input"
