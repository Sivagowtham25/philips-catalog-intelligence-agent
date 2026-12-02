
import sqlite3
from pathlib import Path


# Resolve database path from project root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "database" / "philips_catalog.db"


def get_connection():
    """Create a SQLite connection with dictionary-like rows."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def fetch_rows(table_name, column, value):
    """Fetch rows using a parameterized query."""
    allowed_tables = {
        "electronics_products",
        "electronics_where_we_sell",
        "electronics_product_validity",
        "electronics_price_list",
        "home_appliances_products",
        "home_appliances_where_we_sell",
        "home_appliances_product_validity",
        "home_appliances_price_list",
    }

    if table_name not in allowed_tables:
        raise ValueError("Invalid table name")

    with get_connection() as connection:
        query = f"SELECT * FROM {table_name} WHERE {column} = ?"
        rows = connection.execute(query, (value,)).fetchall()

    return [dict(row) for row in rows]


def search_product(search_text, limit=10):
    """Search products by product ID or product name."""
    results = []

    catalogs = ["electronics", "home_appliances"]

    with get_connection() as connection:
        for catalog in catalogs:
            table = f"{catalog}_products"

            query = f"""
                SELECT *
                FROM {table}
                WHERE product_id = ?
                   OR product_name LIKE ?
                LIMIT ?
            """

            rows = connection.execute(
                query,
                (search_text, f"%{search_text}%", limit)
            ).fetchall()

            for row in rows:
                results.append(dict(row))

    return results


def get_option_price(option_id, country_code):
    """Find country-specific price records for an option."""
    results = []

    country_code = country_code.strip().upper()

    for catalog in ["electronics", "home_appliances"]:
        table = f"{catalog}_price_list"

        rows = fetch_rows(table, "option_id", option_id)

        for row in rows:
            if str(row.get("country", "")).upper() == country_code:
                results.append(row)

    return results


def get_option_details(option_id):
    """Retrieve product, sales, and validity information for an option."""
    details = {
        "option_id": option_id,
        "products": [],
        "sales": [],
        "validity": [],
    }

    for catalog in ["electronics", "home_appliances"]:
        details["products"].extend(
            fetch_rows(f"{catalog}_products", "option_id", option_id)
        )

        details["sales"].extend(
            fetch_rows(f"{catalog}_where_we_sell", "option_id", option_id)
        )

        details["validity"].extend(
            fetch_rows(
                f"{catalog}_product_validity",
                "option_id",
                option_id
            )
        )

    return details


def check_price_and_sales(option_id, country_code):
    """Combine price and sales evidence for a country."""
    country_code = country_code.strip().upper()

    price_records = get_option_price(option_id, country_code)
    option_details = get_option_details(option_id)

    sales_records = []

    for row in option_details["sales"]:
        countries = str(row.get("quotable_countries") or "")
        country_list = [
            item.strip().upper()
            for item in countries.split(";")
        ]

        if country_code in country_list:
            sales_records.append(row)

    return {
        "option_id": option_id,
        "country": country_code,
        "price_records": price_records,
        "sales_records": sales_records,
        "validity_records": option_details["validity"],
        "product_records": option_details["products"],
    }
