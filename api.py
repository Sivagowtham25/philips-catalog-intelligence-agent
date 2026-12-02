
from collections import Counter

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.tools.catalog_analysis import (
    catalog_data_quality_summary,
    find_pricing_issues,
    find_expired_options_still_sold,
    find_unmatched_third_party_parts,
)
from src.tools.catalog_tools import (
    search_product,
    get_option_price,
    check_price_and_sales,
)
from src.agents.groq_agent import ask_agent


app = FastAPI(
    title="Philips Catalog Intelligence API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Philips Catalog Intelligence API"}


@app.get("/api/dashboard/summary")
def dashboard_summary():
    try:
        catalog_summary = catalog_data_quality_summary()
        pricing = find_pricing_issues()
        expired = find_expired_options_still_sold()
        parts = find_unmatched_third_party_parts()

        issue_counts = Counter()
        for record in pricing["records"]:
            for issue in record.get("issues", []):
                issue_counts[issue] += 1

        catalog_totals = {}
        total_products = 0
        total_rows = 0

        for catalog, tables in catalog_summary.items():
            catalog_products = tables.get("products", {}).get("rows", 0)
            catalog_rows = sum(
                table_info.get("rows", 0)
                for table_info in tables.values()
            )

            catalog_totals[catalog] = {
                "products": catalog_products,
                "total_rows": catalog_rows,
            }

            total_products += catalog_products
            total_rows += catalog_rows

        return {
            "catalogs": catalog_totals,
            "total_products": total_products,
            "total_catalog_rows": total_rows,
            "pricing_issue_records": pricing["total_records_with_issues"],
            "pricing_issue_counts": dict(issue_counts),
            "expired_options": {
                "total": expired["total_expired_sales_records"],
                "high_priority": expired["high_priority_count"],
                "informational": expired["informational_count"],
            },
            "unmatched_parts": parts["total_unmatched_parts"],
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/data-quality/pricing")
def pricing_issues(limit: int = Query(default=100, ge=1, le=500)):
    try:
        result = find_pricing_issues()

        issue_counts = Counter()
        for record in result["records"]:
            for issue in record.get("issues", []):
                issue_counts[issue] += 1

        return {
            "checked_on": result["checked_on"],
            "total_records_with_issues": result["total_records_with_issues"],
            "issue_counts": dict(issue_counts),
            "records": result["records"][:limit],
            "returned_records": min(limit, len(result["records"])),
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/data-quality/expired-options")
def expired_options(limit: int = Query(default=100, ge=1, le=500)):
    try:
        result = find_expired_options_still_sold()

        return {
            "checked_on": result["checked_on"],
            "total_expired_sales_records": result["total_expired_sales_records"],
            "high_priority_count": result["high_priority_count"],
            "informational_count": result["informational_count"],
            "high_priority_records": result["high_priority_records"][:limit],
            "informational_records": result["informational_records"][:limit],
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/data-quality/parts")
def unmatched_parts(limit: int = Query(default=100, ge=1, le=500)):
    try:
        result = find_unmatched_third_party_parts()

        return {
            "total_unmatched_parts": result["total_unmatched_parts"],
            "records": result["records"][:limit],
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/catalog/search")
def catalog_search(
    q: str = Query(min_length=1, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
):
    try:
        return {
            "query": q,
            "results": search_product(q, limit),
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/catalog/option/{option_id}/price")
def option_price(
    option_id: str,
    country_code: str = Query(min_length=2, max_length=3),
):
    try:
        return {
            "option_id": option_id,
            "country_code": country_code.upper(),
            "records": get_option_price(option_id, country_code),
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/catalog/option/{option_id}/check")
def option_check(
    option_id: str,
    country_code: str = Query(min_length=2, max_length=3),
):
    try:
        return check_price_and_sales(option_id, country_code)

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        answer = ask_agent(request.question)

        return {
            "question": request.question,
            "answer": answer,
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
