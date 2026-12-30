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
from core.chunking.protected_unit import RestoredUnit, require
from infra.adapters import index_translate_runtime as runtime


def dispatch_verified_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, reservations: tuple[tuple[effect.ReservedEffect, str], ...],
    model: Path, port: int, key: str, check: Callable[[], None], stop: Callable[[], None],
    record_observation: Callable[[int, bytes, str], None],
    *, selection: tuple[str, ...] | None = None,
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
        requests = effect.authority_requests(document, measurements, vocabulary_json)
        objectives = prep.measured_objectives(document, measurements)
        indices = effect._selected_indices(requests, selection)
        effect._verify_document_reservations(tuple(requests[i] for i in indices), reservations)
        for i, index in enumerate(indices, 1):
            objective, candidate, measurement = objectives[index], requests[index], measurements[index]
            prompt, _, pin = measurement
            ids = json.loads(candidate.body)["prompt"]
            observation = runtime.inspect_objective(model, objective.user_message, prompt, ids, get)
            raw = _observation_bytes(objective.digest, candidate, prompt, pin, observation)
            record_observation(i, raw, prep.sha(raw))
            check()
        return effect.dispatch_document(document, measurements, vocabulary_json, reservations,
                                        port, key, check, stop_once, selection=selection)
    except BaseException:
        stop_once()
        raise


def _observation_bytes(objective_digest: str, candidate: prep.PreparedRequest, prompt: bytes,
                       pin: str, observation: dict[str, Any]) -> bytes:
    return json.dumps({"objective": objective_digest, "candidate": candidate.digest,
                       "effect": effect.effect_digest(candidate), "prompt_sha256": prep.sha(prompt),
                       "tokenization_sha256": pin, **observation},
                      ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


def verify_observations(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, model: Path, observations: tuple[tuple[bytes, str], ...],
    *, selection: tuple[str, ...] | None = None,
) -> None:
    """Revalidate persisted observations without an HTTP call or any effect."""
    require(model.is_absolute() and ntpath.normcase(str(model)) == ntpath.normcase(effect._model()),
            "model differs from effect authority")
    requests = effect.authority_requests(document, measurements, vocabulary_json)
    objectives = prep.measured_objectives(document, measurements)
    indices = effect._selected_indices(requests, selection)
    require(len(observations) == len(indices), "observation coverage differs")
    for i, (raw, observation_pin) in zip(indices, observations, strict=True):
        objective, candidate = objectives[i], requests[i]
        prompt, _, pin = measurements[i]
        record = prep._read_object(raw, observation_pin)
        stops = record["stops"]
        require(isinstance(stops, list) and len(stops) == 2, "stop observation coverage differs")
        steps = iter((
            ("/props", None, record["props"]),
            ("/tokenize", stops[0]["request"], stops[0]["response"]),
            ("/tokenize", stops[1]["request"], stops[1]["response"]),
            ("/apply-template", record["template_request"], {"prompt": record["tokenize_request"]["content"]}),
            ("/tokenize", record["tokenize_request"], {"tokens": record["tokens"]}),
        ))

        def get(path: str, body: dict[str, Any] | None) -> dict[str, Any]:
            saved_path, saved_body, response = next(steps)
            require(path == saved_path and body == saved_body, "observation request differs")
            return response

        actual = runtime.inspect_objective(model, objective.user_message, prompt,
                                           json.loads(candidate.body)["prompt"], get)
        require(next(steps, None) is None, "observation coverage differs")
        require(raw == _observation_bytes(objective.digest, candidate, prompt, pin, actual),
                "observation binding or canonical bytes differ")

def execute_document(
    document: PreparedDocument, measurements: tuple[tuple[bytes, bytes, str], ...],
    vocabulary_json: bytes, mandates: tuple[tuple[bytes, str], ...],
    resources: runtime.IndexTranslateResources,
    supervise: Callable[
        [runtime.IndexTranslateResources, PreparedDocument,
         tuple[tuple[bytes, bytes, str], ...], bytes,
         tuple[tuple[effect.ReservedEffect, str], ...]],
        tuple[tuple[tuple[bytes, str], ...], tuple[str, ...], dict[str, Any]],
    ], *, selection: tuple[str, ...] | None = None, available_ram: int | None = None,
    batch: range | None = None,
) -> tuple[RestoredUnit, ...]:
    """Trusted parent connection. The supervisor must establish physical closure.

    Not an authorization or physical supervisor by itself. No retry, rollback
    or receipt writes until all returned observations have been revalidated.
    """
    require(ntpath.normcase(str(resources.model)) == ntpath.normcase(effect._model()),
            "model differs from effect authority")
    reservations = effect.reserve_document(document, measurements, vocabulary_json, mandates,
                                           selection=selection, available_ram=available_ram, batch=batch)
    observations, transports, closure = supervise(
        resources, document, measurements, vocabulary_json, reservations)
    verify_observations(document, measurements, vocabulary_json, resources.model, observations,
                        selection=selection)
    restored = effect.confirm_document(document, measurements, vocabulary_json, reservations,
                                       transports, closure, selection=selection)
    return restored if selection is None or batch is not None else effect.recover_document(
        document, measurements, vocabulary_json, mandates)
