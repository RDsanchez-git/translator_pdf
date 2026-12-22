"""Local development CLI. All work and inspection go through the Python API."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from typing import Any, NoReturn

from apps.bootstrap import local_api as api
from apps.document_coverage import CoverageReport

_STATES = {
    "DELIVERED": (0, "PDF entregado. La validación científica sigue pendiente."),
    "READY": (3, "Etapa disponible. Consultá el expediente antes de continuar."),
    "NOT_STARTED": (4, "Ejecución no iniciada. Revisá recursos y evidencia."),
    "BLOCKED": (5, "Trabajo bloqueado. Conservá el expediente y revisá la etapa."),
    "UNKNOWN": (6, "Efecto incierto. Conservá la evidencia y no reintentes."),
}


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise api.InputError("arguments")


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = _Parser(prog="translator", allow_abbrev=False,
                     description="Traductor local EN→ES de desarrollo. Sin certificación científica.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in (
        ("profiles", "Listar perfiles. Con --config comprueba archivos locales."),
        ("doctor", "Inspeccionar el entorno sin iniciar motores."),
        ("start", "Iniciar un trabajo nuevo."),
        ("status", "Consultar el trabajo sin repetir etapas."),
        ("resume", "Continuar únicamente si la operación lo admite."),
    ):
        sub = commands.add_parser(name, help=description, description=description, allow_abbrev=False)
        sub.add_argument("--config", required=name != "profiles", metavar="TOML", action="append",
                         help="Archivo de trabajo v1. Rutas relativas al archivo.")
        sub.add_argument("--json", action="store_true", help="Salida JSON v1.")
        if name in ("start", "resume"):
            sub.add_argument("--authorize", required=True, action="store_true",
                             help="Autorizar efectos locales de esta invocación.")
    args = parser.parse_args(argv)
    if args.config and len(args.config) != 1:
        raise api.InputError("arguments")
    args.config = args.config[0] if args.config else None
    return args


_COVERAGE_LABELS = {
    "R5-COV-001": "Texto del original sin correspondencia",
    "R5-COV-002": "Texto adicional en la captura",
    "R5-COV-003": "Posible duplicación",
    "R5-COV-004": "Diferencia textual",
    "R5-COV-005": "Caracteres sin bloque",
    "R5-COV-006": "Caracteres de atribución incierta",
    "R5-COV-007": "Página sin texto comparable",
    "R5-COV-008": "Bloque sin contraste concluyente",
}


def _coverage_view(coverage: CoverageReport) -> dict[str, Any]:
    if coverage.state == "FAILED":
        return {"state": "FAILED", "code": "R5-COV-009"}
    warnings = []
    for item in coverage.notices:
        if item.code not in _COVERAGE_LABELS:
            raise ValueError("unknown coverage notice")
        row: dict[str, Any] = {"code": item.code, "page": item.page, "count": item.count}
        # Numeric coordinates only. Never print a provider locator or source text.
        match = re.fullmatch(r"/pages/([0-9]{1,9})/blocks/([0-9]{1,9})((?:/content/[0-9]{1,9})*)",
                             item.locator or "")
        if match and int(match[1])+1 == item.page:
            row["block"] = int(match[2])+1
            if match[3]:
                row["content"] = [int(i)+1 for i in re.findall("[0-9]+", match[3])]
        if item.first_index is not None:
            row["first_index"] = item.first_index
        if item.source is not None:
            row.update(source_range=item.source, capture_range=item.capture)
        warnings.append(row)
    return {"state": "OBSERVED", "pages": coverage.pages, "blocks": dict(coverage.blocks),
            "warnings": warnings}


def _print_coverage(view: dict[str, Any], stream: Any) -> None:
    if view["state"] == "FAILED":
        print("[R5-COV-009] No se pudo verificar la cobertura de la captura.", file=stream)
        return
    notices = view["warnings"]
    print(f"Cobertura de captura · {view['pages']} páginas · {len(notices)} avisos", file=stream)
    blocks = view["blocks"]
    partial = blocks.get("anchored_prose", 0)
    preserved = blocks.get("protected", 0) + blocks.get("visual", 0)
    print(f"Coincidencias textuales: {blocks.get('equal', 0)} · Prosa anclada: {partial} · "
          f"Protegidos o visuales: {preserved} · Recuperados: {blocks.get('recovered', 0)}",
          file=stream)
    for row in notices[:5]:
        where = f"pág. {row['page']}"
        if "block" in row:
            where += f", bloque {row['block']}"
            for child in row.get("content", ()):
                where += f".{child}"
        if "first_index" in row:
            where += f", índice inicial {row['first_index']}"
        print(f"[{row['code']}] {where} · {_COVERAGE_LABELS[row['code']]} ({row['count']})", file=stream)
    if len(notices) > 5:
        print("Consultá status con --json para ver todos los avisos.", file=stream)


def _execute(args: argparse.Namespace) -> tuple[int, dict[str, Any]]:
    if args.command in ("profiles", "doctor"):
        report = api.inspect_local(args.config, doctor=args.command == "doctor")
        ok = all(v in ("PRESENT", "COMPATIBLE", "EXISTS", "ABSENT", "UNCHECKED")
                 for v in report["checks"].values())
        return (0 if ok else 1), {**report, "message": (
            "Inventario local. Elegibilidad, integridad completa y desconexión sin verificar."
            if ok else "Revisá los recursos indicados. Elegibilidad sin verificar.")}
    result = api.run_pdf(args.config, mode=args.command,
                         execution_authorized=getattr(args, "authorize", False))
    code, message = _STATES[result.state]
    report = {"state": result.state, "stage": result.stage, "message": message,
              "translation_states": dict(Counter(u.translation.state for u in result.uncertainties)),
              "observations": len(result.observations), "has_reason": bool(result.reason)}
    if result.reason:
        report["reason"] = {
            "[R5-COV-009] capture inspection failed": "COVERAGE_FAILED",
            "generation RAM guard before Job": "LOW_RAM",
            "generation RAM guard not remediated": "LOW_RAM",
            "unresolved translation attempt": "UNRESOLVED_TRANSLATION",
            "dossier exists without retained confirmation pin": "MISSING_CONFIRMATION",
            "[R5-EXTRACT-001] invalid or oversized visual": "VISUAL_DIMENSIONS",
            "[R5-EXTRACT-001] unreadable visual asset": "UNREADABLE_VISUAL",
            "[R5-EXTRACT-001] invalid visual bitmap": "UNREADABLE_VISUAL",
            "[R5-EXTRACT-001] uniform visual asset": "UNIFORM_VISUAL",
            "compiler missing glyph": "MISSING_GLYPH",
            "unsupported active math token": "UNSUPPORTED_MATH",
            "unsupported active math command": "UNSUPPORTED_MATH",
            "matrix column limit exceeded": "MATRIX_COLUMN_LIMIT",
            "missing or empty math argument": "INVALID_MATH_ARGUMENT",
            "unsupported active math": "UNSUPPORTED_MATH",
            "unsupported literal URL": "UNSUPPORTED_LINK",
            "visual reference mismatch": "VISUAL_REFERENCE_MISMATCH",
            "visual parent mismatch": "VISUAL_PARENT_MISMATCH",
            "document page order differs": "PAGE_ORDER",
            "document block order differs": "BLOCK_ORDER",
            "noncontiguous document group": "NONCONTIGUOUS_GROUP",
            "unsupported heading level": "UNSUPPORTED_HEADING",
            "unsupported locator/anchor/continuation": "UNSUPPORTED_STRUCTURE",
            "PDF destination differs": "DESTINATION_MISMATCH",
        }.get(result.reason.removeprefix("[R5-UNIT-001] "), "SEE_LOCAL_EVIDENCE")
        if report["reason"] == "MISSING_CONFIRMATION":
            report["message"] = "Etapa sin confirmación. Conservá el expediente. No fuerces la reanudación."
        elif report["reason"] == "MISSING_GLYPH":
            report["message"] = "El compilador informó caracteres ausentes. Conservá el expediente."
        # Expose only controlled categories and numeric coordinates, never native text.
        match = re.fullmatch(
            r"\[R5-EXTRACT-001\] (unsupported block type [a-z_]+ at|unsupported code (?:body|group|crop)) "
            r"/pages/([0-9]{1,9})/blocks/([0-9]{1,9})(?:/content/[0-9]+)*", result.reason)
        if match:
            code_block = match[1] == "unsupported block type code at" or match[1].startswith("unsupported code")
            report["reason"] = "UNSUPPORTED_CODE_BLOCK" if code_block else "UNSUPPORTED_BLOCK"
            label = "Bloque de código" if code_block else "Bloque"
            report["message"] = (f"{label} no admitido en página {int(match[2])+1}, "
                                 f"bloque {int(match[3])+1}. Conservá el expediente.")
    if result.compiled is not None:
        pdf = result.compiled.artifact
        report["artifact"] = {"sha256": pdf.sha256, "bytes": pdf.size, "pages": pdf.pages_reported}
        if pdf.layout_warnings:
            report["layout_warnings"] = list(pdf.layout_warnings)
            report["message"] = message + " Revisá la composición del PDF antes de usarlo."
        report["scientific_warnings"] = len(result.compiled.scientific_problems)
        if result.state == "DELIVERED":
            report["destination"] = "config.destination" if args.json else str(pdf.pdf)
    if result.coverage is not None:
        report["coverage"] = _coverage_view(result.coverage)
        if result.coverage.state == "FAILED":
            report["message"] += " Falló la verificación de cobertura."
        elif result.coverage.notices:
            report["message"] += " Revisá los avisos de cobertura contra el original."
    return code, report


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    command = None
    try:
        args = _parse(argv)
        command = args.command
        code, report = _execute(args)
    except api.BusyError:
        code, report = 7, {"error": "BUSY", "message": "Otra operación activa o bloqueo no disponible."}
    except api.InputError as exc:
        if command is None:
            code, report = 2, {"error": "USAGE", "message": "Revisá argumentos y permisos con --help."}
        else:
            detail = {
                "unsupported schema_version": "Usá schema_version = 1.",
                "start requires fresh work and destination": "Trabajo o destino ocupado. Consultá status.",
                "explicit declarations required": "Faltan declaraciones explícitas del trabajo.",
                "unknown translation profile": "Revisá el perfil de traducción con profiles.",
                "unsupported extraction provider/profile": "Revisá el perfil de extracción con profiles.",
                "Windows x64 Python 3.11.9 required": "Se requiere Windows x64 con Python 3.11.9.",
                "pypdfium2 version differs": "Se requiere pypdfium2 5.15.2.",
            }.get(str(exc), "Revisá el TOML, los originales y los recursos locales.")
            code, report = 2, {"error": "INPUT", "message": detail}
    except (OSError, ValueError, RuntimeError, OverflowError, TypeError):
        code, report = 8, {"error": "OPERATION_ERROR", "message":
                           "Revisá la identidad y el expediente. No repitas la ejecución."}
    payload = {"schema_version": 1, "command": command, "exit_code": code, **report}
    if "--json" in argv:
        print(json.dumps(payload, ensure_ascii=True, allow_nan=False, sort_keys=True))
    else:
        stream = sys.stderr if "error" in report else sys.stdout
        print(report["message"], file=stream)
        for name, value in report.items():
            if name == "coverage" and isinstance(value, dict):
                _print_coverage(value, stream)
            elif name != "message":
                print(name, json.dumps(value, ensure_ascii=True) if isinstance(value, dict) else value,
                      file=stream)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
