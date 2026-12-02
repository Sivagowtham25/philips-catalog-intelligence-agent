
import sqlite3
from pathlib import Path
from datetime import date


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "database" / "philips_catalog.db"


CATALOGS = {
    "electronics": {
        "products": "electronics_products",
        "prices": "electronics_price_list",
        "sales": "electronics_where_we_sell",
        "validity": "electronics_product_validity",
        "parts": "electronics_third_party_parts",
    },
    "home_appliances": {
        "products": "home_appliances_products",
        "prices": "home_appliances_price_list",
        "sales": "home_appliances_where_we_sell",
        "validity": "home_appliances_product_validity",
        "parts": "home_appliances_third_party_parts",
    },
}


def get_connection():
    return sqlite3.connect(DB_PATH)


def catalog_data_quality_summary():
    """Return row counts and key missing-field counts."""

    conn = get_connection()
    cursor = conn.cursor()
    results = {}

    for catalog, tables in CATALOGS.items():
        results[catalog] = {}

        for category, table in tables.items():
            row_count = cursor.execute(
                f'SELECT COUNT(*) FROM "{table}"'
            ).fetchone()[0]

            results[catalog][category] = {
                "table": table,
                "rows": row_count,
            }

    conn.close()
    return results


def find_pricing_issues():
    """
    Detect pricing conditions defined in the pricing policy.

    NPI missing-price rows are reported separately.
    """

    conn = get_connection()
    cursor = conn.cursor()
    today = date.today().isoformat()
    issues = []

    for catalog, tables in CATALOGS.items():
        table = tables["prices"]

        rows = cursor.execute(
            f"""
            SELECT
                option_id,
                business_unit,
                country,
                currency,
                cost_price,
                list_price,
                price_status,
                is_npi
            FROM "{table}"
            """
        ).fetchall()

        columns = [
            "option_id",
            "business_unit",
            "country",
            "currency",
            "cost_price",
            "list_price",
            "price_status",
            "is_npi",
        ]

        for raw_row in rows:
            row = dict(zip(columns, raw_row))

            cost = row["cost_price"]
            list_price = row["list_price"]
            status = row["price_status"]
            npi = row["is_npi"]

            issue_types = []

            if status == "Cost and list price missing":
                if npi == "Yes":
                    issue_types.append("NPI, price pending")
                else:
                    issue_types.append("Missing price violation")

            if status == "List price not refreshed":
                issue_types.append("List price not refreshed")

            if status == "Available" and not row["currency"]:
                issue_types.append("Available price missing currency")

            if (
                cost is not None
                and list_price is not None
                and cost > 0
                and list_price == cost
            ):
                issue_types.append("Zero-margin serious violation")

            if (
                cost is not None
                and list_price is not None
                and cost > 0
                and list_price < cost * 1.2
                and list_price != cost
            ):
                issue_types.append("Below minimum 20% margin")

            if issue_types:
                issues.append({
                    "catalog": catalog,
                    **row,
                    "issues": issue_types,
                })

    conn.close()

    return {
        "checked_on": today,
        "total_records_with_issues": len(issues),
        "records": issues,
    }



def find_expired_options_still_sold():
    """
    Find options whose validity has expired but which remain
    in the where_we_sell table.

    Classifies expired options by the has_price sales flag:
    - Yes: high-priority review
    - No: informational
    """

    conn = get_connection()
    cursor = conn.cursor()
    today = date.today().isoformat()

    high_priority_records = []
    informational_records = []

    for catalog, tables in CATALOGS.items():
        sales_table = tables["sales"]
        validity_table = tables["validity"]

        rows = cursor.execute(
            f"""
            SELECT
                s.product_id,
                s.product_name,
                s.option_id,
                s.option_name,
                s.has_price,
                v.valid_to
            FROM "{sales_table}" s
            JOIN "{validity_table}" v
              ON s.product_id = v.product_id
             AND s.option_id = v.option_id
            WHERE s.option_id IS NOT NULL
              AND TRIM(s.option_id) != ''
              AND v.valid_to IS NOT NULL
              AND v.valid_to != ''
              AND v.valid_to < ?
            """,
            (today,),
        ).fetchall()

        for row in rows:
            record = {
                "catalog": catalog,
                "product_id": row[0],
                "product_name": row[1],
                "option_id": row[2],
                "option_name": row[3],
                "has_price": row[4],
                "valid_to": row[5],
            }

            if str(row[4]).strip().lower() == "yes":
                high_priority_records.append(record)
            else:
                informational_records.append(record)

    conn.close()

    all_records = high_priority_records + informational_records

    return {
        "checked_on": today,
        "total_expired_sales_records": len(all_records),
        "high_priority_count": len(high_priority_records),
        "informational_count": len(informational_records),
        "high_priority_records": high_priority_records,
        "informational_records": informational_records,
        "records": all_records,
    }


def find_unmatched_third_party_parts():
    """Find parts whose linked product_id is absent from products."""

    conn = get_connection()
    cursor = conn.cursor()
    results = []

    for catalog, tables in CATALOGS.items():
        parts_table = tables["parts"]
        products_table = tables["products"]

        rows = cursor.execute(
            f"""
            SELECT
                p.item_id,
                p.description,
                p.linked_product_id,
                p.catalog_status
            FROM "{parts_table}" p
            LEFT JOIN "{products_table}" pr
              ON p.linked_product_id = pr.product_id
            WHERE pr.product_id IS NULL
            """
        ).fetchall()

        for row in rows:
            results.append({
                "catalog": catalog,
                "item_id": row[0],
                "description": row[1],
                "linked_product_id": row[2],
                "catalog_status": row[3],
            })

    conn.close()

    return {
        "total_unmatched_parts": len(results),
        "records": results,
    }


if __name__ == "__main__":
    print("\nCATALOG DATA QUALITY SUMMARY")
    print(catalog_data_quality_summary())

    print("\nPRICING ISSUES")
    pricing = find_pricing_issues()
    print("Records:", pricing["total_records_with_issues"])

    print("\nEXPIRED OPTIONS STILL SOLD")
    expired = find_expired_options_still_sold()
    print("Records:", expired["total_expired_sales_records"])

    print("\nUNMATCHED THIRD-PARTY PARTS")
    parts = find_unmatched_third_party_parts()
    print("Records:", parts["total_unmatched_parts"])
