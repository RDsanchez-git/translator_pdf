"""Durable profile integrity and rendering after a SQLite restart."""
import sqlite3
from typing import cast

import pytest

from core.document_profile.models import (
    InferredDocumentProfile, PageLayout, ProfileDiagnostics, SamplingCoverage,
)
from core.compiler.rendering.context import RenderContextFactory
from core.domain.document import DocumentType
from infra.db.profile_store import SQLiteProfileStore


def _profile(layout=PageLayout.SINGLE_COLUMN, kind=None):
    return InferredDocumentProfile(layout=layout, document_type=kind)


def test_profile_survives_independent_connection_and_restart(tmp_path):
    path = tmp_path / "documents.db"
    chosen_kind = next(iter(DocumentType))
    expected = _profile(PageLayout.DOUBLE_COLUMN, chosen_kind)
    with sqlite3.connect(path) as router:
        SQLiteProfileStore(router).save("doc", expected)
    with sqlite3.connect(path) as assembler:
        assert SQLiteProfileStore(assembler).get("doc") == expected


def test_profile_replay_is_idempotent(tmp_path):
    path = tmp_path / "documents.db"
    with sqlite3.connect(path) as conn:
        store = SQLiteProfileStore(conn)
        store.save("doc", _profile())
        store.save("doc", _profile())
        assert conn.execute("SELECT COUNT(*) FROM inferred_document_profiles").fetchone() == (1,)


def test_conflicting_profile_replay_never_overwrites(tmp_path):
    path = tmp_path / "documents.db"
    with sqlite3.connect(path) as conn:
        store = SQLiteProfileStore(conn)
        store.save("doc", _profile())
        with pytest.raises(ValueError, match="G3_B4_4_PROFILE_REPLAY_CONFLICT"):
            store.save("doc", _profile(PageLayout.DOUBLE_COLUMN))
        assert store.get("doc") == _profile()


def test_profile_not_found_returns_none(tmp_path):
    with sqlite3.connect(tmp_path / "documents.db") as conn:
        assert SQLiteProfileStore(conn).get("unknown") is None


def test_profile_document_isolation(tmp_path):
    with sqlite3.connect(tmp_path / "documents.db") as conn:
        store = SQLiteProfileStore(conn)
        store.save("one", _profile())
        store.save("two", _profile(PageLayout.DOUBLE_COLUMN))
        assert store.get("one") == _profile()
        assert store.get("two") == _profile(PageLayout.DOUBLE_COLUMN)


def test_profile_integrity_rejects_tampered_row(tmp_path):
    with sqlite3.connect(tmp_path / "documents.db") as conn:
        store = SQLiteProfileStore(conn)
        store.save("doc", _profile())
        conn.execute("UPDATE inferred_document_profiles SET layout='double_column'")
        conn.commit()
        with pytest.raises(ValueError, match="G3_B4_4_PROFILE_HASH_DRIFT"):
            store.get("doc")


def test_profile_invalid_enum_rejected_on_read_even_if_hash_matches(tmp_path):
    with sqlite3.connect(tmp_path / "documents.db") as conn:
        store = SQLiteProfileStore(conn)
        store.save("doc", _profile())
        layout = "unrecognized_layout"
        conn.execute("UPDATE inferred_document_profiles SET layout=?, profile_sha256=?",
                     (layout, store._digest("doc", layout, None)))
        conn.commit()
        with pytest.raises(ValueError, match="G3_B4_4_CORRUPT_PROFILE_ENUM"):
            store.get("doc")


def test_profile_invalid_type_rejected(tmp_path):
    with sqlite3.connect(tmp_path / "documents.db") as conn:
        store = SQLiteProfileStore(conn)
        with pytest.raises(ValueError, match="G3_B4_4_INVALID_PROFILE_ENUM"):
            store.save("doc", _profile(cast(PageLayout, "single_column")))


@pytest.mark.integration
def test_physical_evidence_survives_restart_and_constrains_rendering(tmp_path):
    evidence = ProfileDiagnostics(
        layout_confidence=0.9, type_confidence=0.8,
        sampling_coverage=SamplingCoverage.INDETERMINATE,
        sampling_reasons=("legacy:UNVERIFIED_PHYSICAL_PROVENANCE",),
        geometry_reasons=("node:PAGE_WIDTH_UNVERIFIED",),
    )
    profile = InferredDocumentProfile(
        layout=PageLayout.DOUBLE_COLUMN, document_type=None,
        physical_diagnostics=evidence,
    )
    path = tmp_path / "documents.db"
    with sqlite3.connect(path) as conn:
        SQLiteProfileStore(conn).save("doc", profile)
    with sqlite3.connect(path) as conn:
        store = SQLiteProfileStore(conn)
        loaded = store.get("doc")
        assert loaded == profile
        assert loaded is not None
        assert "twocolumn" not in " ".join(
            RenderContextFactory.create(loaded).structure.begin_document()
        )
        store.save("doc", profile)
        different = InferredDocumentProfile(
            layout=PageLayout.DOUBLE_COLUMN, document_type=None,
            physical_diagnostics=ProfileDiagnostics(
                layout_confidence=0.9, type_confidence=0.8,
                sampling_coverage=SamplingCoverage.STRICT_SCOPE,
            ),
        )
        with pytest.raises(ValueError, match="G3_B4_4_PROFILE_REPLAY_CONFLICT"):
            store.save("doc", different)
        conn.execute(
            "UPDATE inferred_document_profiles SET diagnostics_json='{}' WHERE document_id='doc'"
        )
        conn.commit()
        with pytest.raises(ValueError, match="PPPR_G2_PROFILE_DIAGNOSTICS_HASH_DRIFT"):
            store.get("doc")


@pytest.mark.integration
def test_legacy_profile_migrates_as_unverified_not_as_accredited(tmp_path):
    with sqlite3.connect(tmp_path / "legacy.db") as conn:
        conn.execute("""CREATE TABLE inferred_document_profiles (
            document_id TEXT PRIMARY KEY NOT NULL,
            layout TEXT NOT NULL, document_type TEXT, profile_sha256 TEXT NOT NULL
        )""")
        digest = SQLiteProfileStore._digest("doc", PageLayout.DOUBLE_COLUMN.value, None)
        conn.execute(
            "INSERT INTO inferred_document_profiles VALUES (?,?,?,?)",
            ("doc", PageLayout.DOUBLE_COLUMN.value, None, digest),
        )
        conn.commit()
        store = SQLiteProfileStore(conn)
        legacy = store.get("doc")
        assert legacy is not None
        assert legacy.physical_diagnostics is None
        assert "twocolumn" not in " ".join(
            RenderContextFactory.create(legacy).structure.begin_document()
        )
