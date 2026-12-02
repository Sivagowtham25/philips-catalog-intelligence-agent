
import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "database" / "philips_catalog.db"
REPORT_PATH = PROJECT_ROOT / "data" / "processed" / "catalog_profile.txt"


def quote_identifier(name):
    """Safely quote SQLite table and column identifiers."""
    return '"' + name.replace('"', '""') + '"'


def analyze_catalog():
    if not DB_PATH.exists():
        print(f"Database not found: {DB_PATH}")
        return

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    report = []

    tables = cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """).fetchall()

    report.append("PHILIPS CATALOG DATA PROFILE")
    report.append("=" * 70)
    report.append(f"Database: {DB_PATH}")
    report.append(f"Total tables: {len(tables)}")
    report.append("")

    for (table_name,) in tables:
        table = quote_identifier(table_name)

        row_count = cursor.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        columns = cursor.execute(
            f"PRAGMA table_info({table})"
        ).fetchall()

        report.append("=" * 70)
        report.append(f"TABLE: {table_name}")
        report.append(f"TOTAL ROWS: {row_count}")
        report.append("-" * 70)

        report.append("COLUMN STRUCTURE:")

        for column in columns:
            column_name = column[1]
            data_type = column[2] or "UNSPECIFIED"
            is_primary_key = column[5] == 1

            report.append(
                f"- {column_name} | "
                f"Type: {data_type} | "
                f"Primary Key: {is_primary_key}"
            )

        report.append("")
        report.append("DATA QUALITY:")

        for column in columns:
            column_name = column[1]
            quoted_column = quote_identifier(column_name)

            missing_count = cursor.execute(
                f"""
                SELECT COUNT(*)
                FROM {table}
                WHERE {quoted_column} IS NULL
                   OR TRIM(CAST({quoted_column} AS TEXT)) = ''
                """
            ).fetchone()[0]

            distinct_count = cursor.execute(
                f"""
                SELECT COUNT(DISTINCT {quoted_column})
                FROM {table}
                """
            ).fetchone()[0]

            missing_percentage = (
                (missing_count / row_count) * 100
                if row_count else 0
            )

            report.append(
                f"- {column_name}: "
                f"Missing = {missing_count} "
                f"({missing_percentage:.2f}%), "
                f"Distinct values = {distinct_count}"
            )

        report.append("")

    conn.close()

    REPORT_PATH.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("Catalog profiling completed.")
    print(f"Tables analyzed: {len(tables)}")
    print(f"Report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    analyze_catalog()
