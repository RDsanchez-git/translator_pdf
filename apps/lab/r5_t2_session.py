"""Bind live pre-dispatch observations to the existing T2 effect consumer.

The caller is the trusted supervised worker. No server launch or confirmation
here; successful return is transport observation, not a durable response.
"""
from collections.abc import Callable
import json
from pathlib import Path
from typing import Any
import ntpath

from apps.lab import r5_t2_effect as effect
from apps.lab import r5_t2_preparation as prep
from core.chunking.document_preparation import PreparedDocument
from core.chunking.protected_unit import require
from infra.adapters import index_translate_runtime as runtime


def dispatch_verified_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, reservations: tuple[tuple[effect.ReservedEffect, str], ...],
    model: Path, port: int, key: str, check: Callable[[], None], stop: Callable[[], None],
    record_observation: Callable[[int, bytes, str], None],
) -> tuple[str, ...]:
    """Verify every effective objective in the same server before any completion."""
    stopped = False

    def stop_once() -> None:
        nonlocal stopped
        if not stopped:
            stopped = True
            stop()

    def get(path: str, body: dict[str, Any] | None) -> dict[str, Any]:
        check()
        status, data = runtime.request(port, key, path, body)
        check()
        require(status == 200, "live probe HTTP differs: " + path)
        return data

    try:
        require(model.is_absolute() and ntpath.normcase(str(model)) == ntpath.normcase(effect._model()),
                "model differs from effect authority")
        requests = prep.prepare_document_requests(document, measurements, vocabulary_json)
        objectives = prep.prepare_document_objectives(document)
        effect._verify_document_reservations(requests, reservations)
        for i, (objective, candidate, measurement) in enumerate(
                zip(objectives, requests, measurements, strict=True), 1):
            prompt, _, pin = measurement
            ids = json.loads(candidate.body)["prompt"]
            observation = runtime.inspect_objective(model, objective.user_message, prompt, ids, get)
            raw = json.dumps({"objective": objective.digest, "candidate": candidate.digest,
                              "effect": effect.effect_digest(candidate), "prompt_sha256": prep.sha(prompt),
                              "tokenization_sha256": pin, **observation},
                             ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")
            record_observation(i, raw, prep.sha(raw))
            check()
        return effect.dispatch_document(document, measurements, vocabulary_json, reservations,
                                        port, key, check, stop_once)
    except BaseException:
        stop_once()
        raise
