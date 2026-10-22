"""Agent 2: Data Discovery and Schema Agent — discovers tables, columns, relationships, and data quality."""
import sqlite3
from typing import Any, Dict, List

from app.database.manager import db_manager
from app.models.schemas import ColumnProfile, ForeignKeyRelation, SchemaDiscoveryOutput, TableSchema


class SchemaDiscoveryAgent:
    """Inspects database tables, column semantics, foreign keys, sample rows, and data quality without full scans."""

    def __init__(self) -> None:
        self._cache: Dict[str, SchemaDiscoveryOutput] = {}

    def discover(self, dataset_id: str, force_refresh: bool = False) -> SchemaDiscoveryOutput:
        if not force_refresh and dataset_id in self._cache:
            return self._cache[dataset_id]

        ds_info = db_manager.get_dataset(dataset_id)
        conn = db_manager.get_readonly_connection(dataset_id)
        try:
            cur = conn.cursor()
            tables_raw = cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()

            table_schemas: List[TableSchema] = []
            all_relationships: List[ForeignKeyRelation] = []
            quality_warnings: List[str] = []

            for (tbl_name,) in tables_raw:
                row_count_row = cur.execute(f'SELECT COUNT(*) FROM "{tbl_name}"').fetchone()
                row_count = int(row_count_row[0]) if row_count_row else 0

                pragma_cols = cur.execute(f'PRAGMA table_info("{tbl_name}")').fetchall()
                pragma_fks = cur.execute(f'PRAGMA foreign_key_list("{tbl_name}")').fetchall()

                fks: List[ForeignKeyRelation] = []
                for fk in pragma_fks:
                    rel = ForeignKeyRelation(
                        from_table=tbl_name,
                        from_column=fk["from"],
                        to_table=fk["table"],
                        to_column=fk["to"],
                    )
                    fks.append(rel)
                    all_relationships.append(rel)

                sample_rows_raw = cur.execute(f'SELECT * FROM "{tbl_name}" LIMIT 5').fetchall()
                sample_rows = [dict(r) for r in sample_rows_raw]

                columns: List[ColumnProfile] = []
                primary_keys: List[str] = []
                table_alerts: List[str] = []

                for col_info in pragma_cols:
                    col_name = col_info["name"]
                    col_type = (col_info["type"] or "TEXT").upper()
                    is_pk = bool(col_info["pk"])
                    nullable = not bool(col_info["notnull"])
                    if is_pk:
                        primary_keys.append(col_name)

                    # Bounded statistics query
                    stats_sql = f'''
                        SELECT
                            SUM(CASE WHEN "{col_name}" IS NULL OR CAST("{col_name}" AS TEXT) = '' THEN 1 ELSE 0 END) AS missing_cnt,
                            COUNT(DISTINCT "{col_name}") AS distinct_cnt,
                            MIN("{col_name}") AS min_val,
                            MAX("{col_name}") AS max_val
                        FROM "{tbl_name}"
                    '''
                    stats_row = cur.execute(stats_sql).fetchone()
                    missing_cnt = int(stats_row["missing_cnt"] or 0) if stats_row else 0
                    distinct_cnt = int(stats_row["distinct_cnt"] or 0) if stats_row else 0
                    min_val = stats_row["min_val"] if stats_row else None
                    max_val = stats_row["max_val"] if stats_row else None
                    missing_pct = round((missing_cnt / row_count) * 100.0, 2) if row_count > 0 else 0.0

                    semantic_role = self._infer_semantic_role(col_name, col_type, distinct_cnt, row_count)
                    mean_val = None
                    if semantic_role == "numerical" and row_count > 0:
                        mean_row = cur.execute(f'SELECT ROUND(AVG("{col_name}"), 2) FROM "{tbl_name}"').fetchone()
                        if mean_row and mean_row[0] is not None:
                            mean_val = float(mean_row[0])

                    sample_vals = [r.get(col_name) for r in sample_rows if r.get(col_name) is not None][:3]

                    if missing_pct > 5.0:
                        alert = f"Column '{tbl_name}.{col_name}' has {missing_pct}% missing values ({missing_cnt} rows)."
                        table_alerts.append(alert)
                        quality_warnings.append(alert)

                    columns.append(
                        ColumnProfile(
                            name=col_name,
                            data_type=col_type,
                            semantic_role=semantic_role,
                            nullable=nullable,
                            is_primary_key=is_pk,
                            missing_count=missing_cnt,
                            missing_pct=missing_pct,
                            distinct_count=distinct_cnt,
                            sample_values=sample_vals,
                            min_value=min_val,
                            max_value=max_val,
                            mean_value=mean_val,
                        )
                    )

                # Check duplicate rows on bounded sample
                dup_count = 0
                if row_count > 0 and columns:
                    all_col_names = ", ".join(f'"{c.name}"' for c in columns)
                    distinct_rows_row = cur.execute(
                        f'SELECT COUNT(*) FROM (SELECT DISTINCT {all_col_names} FROM "{tbl_name}")'
                    ).fetchone()
                    distinct_total = int(distinct_rows_row[0]) if distinct_rows_row else row_count
                    dup_count = max(0, row_count - distinct_total)
                    if dup_count > 0:
                        alert = f"Table '{tbl_name}' contains {dup_count} duplicate rows."
                        table_alerts.append(alert)
                        quality_warnings.append(alert)

                table_schemas.append(
                    TableSchema(
                        table_name=tbl_name,
                        row_count=row_count,
                        duplicate_row_count=dup_count,
                        columns=columns,
                        primary_keys=primary_keys,
                        foreign_keys=fks,
                        sample_rows=sample_rows,
                        quality_alerts=table_alerts,
                    )
                )

            # Infer implicit foreign keys if PRAGMA foreign_key_list was empty (e.g. uploaded Excel sheets)
            if not all_relationships and len(table_schemas) > 1:
                all_relationships = self._infer_relationships(table_schemas)

            penalty = min(35.0, len(quality_warnings) * 5.0)
            output = SchemaDiscoveryOutput(
                dataset_id=dataset_id,
                dataset_name=ds_info["name"],
                dialect="sqlite",
                tables=table_schemas,
                relationships=all_relationships,
                overall_quality_score=round(100.0 - penalty, 1),
                quality_warnings=quality_warnings,
            )
            self._cache[dataset_id] = output
            return output
        finally:
            conn.close()

    @staticmethod
    def _infer_semantic_role(col_name: str, col_type: str, distinct_cnt: int, row_count: int) -> str:
        low = col_name.lower()
        if low.endswith("_id") or low in {"row_id", "id", "postal_code"}:
            return "identifier"
        if any(k in low for k in ("date", "month", "quarter", "year", "time")):
            return "date"
        if any(t in col_type for t in ("INT", "REAL", "FLOAT", "DOUBLE", "NUMERIC", "DECIMAL")):
            return "numerical"
        if distinct_cnt <= 50 or (row_count > 0 and distinct_cnt / row_count < 0.25):
            return "categorical"
        return "text"

    @staticmethod
    def _infer_relationships(tables: List[TableSchema]) -> List[ForeignKeyRelation]:
        rels: List[ForeignKeyRelation] = []
        pk_map = {}
        for t in tables:
            for c in t.columns:
                if c.name.endswith("_id") and c.distinct_count == t.row_count and t.row_count > 0:
                    pk_map[c.name] = t.table_name
        for t in tables:
            for c in t.columns:
                if c.name in pk_map and pk_map[c.name] != t.table_name:
                    rels.append(
                        ForeignKeyRelation(
                            from_table=t.table_name,
                            from_column=c.name,
                            to_table=pk_map[c.name],
                            to_column=c.name,
                        )
                    )
        return rels


schema_discovery_agent = SchemaDiscoveryAgent()
