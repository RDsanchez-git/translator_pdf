import sqlite3
from hashlib import sha256

from core.execution.ports import MaterializedPlanePort, ProjectionRecord


class MaterializedPlaneRepository(MaterializedPlanePort):
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_assemblable_chunks(
        self, document_id: str, ast_hash: str, expected_node_ids: list[str],
        required_projection_v: int,
    ) -> list[ProjectionRecord]:
        if not expected_node_ids:
            return []
        placeholders = ",".join("?" * len(expected_node_ids))
        query = f"""
            SELECT node_id, normalized_response, projection_version, normalized_hash
            FROM valid_chunks_cache
            WHERE document_id = ? AND ast_hash = ? AND projection_version = ?
              AND node_id IN ({placeholders})
        """
        params = [document_id, ast_hash, required_projection_v] + expected_node_ids
        rows = self.conn.execute(query, params).fetchall()
        result: list[ProjectionRecord] = []
        for node_id, normalized_text, version, stored_hash in rows:
            # Validate the exact bytes the compiler will consume, before handing
            # any ProjectionRecord to the assembly resolver.
            if not isinstance(normalized_text, str) or not isinstance(stored_hash, str):
                raise ValueError("G3_B4_4_INVALID_PROJECTION: " + str(node_id))
            actual_hash = sha256(normalized_text.encode("utf-8")).hexdigest()
            if stored_hash != actual_hash:
                raise ValueError("G3_B4_4_PROJECTION_HASH_DRIFT: " + str(node_id))
            result.append(ProjectionRecord(
                node_id=node_id, normalized_response=normalized_text,
                projection_version=version,
            ))
        return result
