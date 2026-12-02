# Philips Hackathon — Catalog & Policy Agentic AI

## Project Overview

This project is being developed for a Philips hackathon demo. The goal is to build an agentic AI assistant that can answer catalog and quotation-related questions using:

- Structured product and pricing catalogs
- Product sales-country and validity information
- Third-party parts data
- Five policy documents
- A Groq-hosted language model for orchestration and natural-language explanations

The solution should use deterministic database tools for catalog facts and policy retrieval for policy-grounded answers. The LLM should not guess prices, eligibility, validity, or policy rules.

> **Status note:** This README summarizes the work and findings discussed so far. The data-preparation script was provided, but successful execution has not yet been confirmed. Components marked as planned are not yet verified as implemented.

## Source Data

Place the Excel workbooks in `data/raw/`:

- `electronics_catalog.xlsx`
- `home_appliances_catalog.xlsx`

Each workbook contains these sheets:

| Sheet | Purpose |
|---|---|
| `products` | Product and option attributes |
| `where_we_sell` | Sales availability, price flag, countries, and serviceability |
| `product_validity` | Option/product validity dates and ownership/business unit |
| `price_list` | Country/business-unit-specific price and status |
| `third_party_parts` | Parts, linked products, origin, distribution, and status |

The project also uses five policy documents, intended to be placed in `documents/policies/`. Their contents must be indexed and cited by the application; policy rules must not be fabricated.

## Data Profiling Notes

Initial inspection found:

- No exact whole-row duplicates in the inspected sheets.
- Repeated `product_id` values are expected when products have multiple options.
- Many rows have missing `option_id`, origin, quotable-country, service-plan, or serviceable-country values.
- Some price records have missing currency and/or cost/list prices.
- The candidate price key `option_id + business_unit + country` had no duplicate key rows in the initial profile.
- Some product options have no price row. This must be evaluated against `has_price`, country eligibility, business-unit matching, and other conditions before labeling it an issue.
- Third-party parts contain unmatched linked-product IDs that require investigation.
- Invalid validity intervals were found in both catalogs.
- Country-list expansion can create very large joins and misleading unmatched results. Apply eligibility logic before reporting price gaps.

### Price status counts recorded

| Catalog | Available | Cost and list price missing | List price not refreshed |
|---|---:|---:|---:|
| Electronics | 2,097 | 64 | 16 |
| Home appliances | 2,150 | 49 | 15 |

Sales `has_price` counts recorded:

| Catalog | No | Yes |
|---|---:|---:|
| Electronics | 1,374 | 825 |
| Home appliances | 1,388 | 888 |

These are profiling results from the earlier inspection and should be revalidated against the cleaned database if the source files change.

## Demonstration Scenarios

### 1. Missing country-specific price — EO-10001, Denmark

The electronics sales row reports `has_price = Yes` and lists DK among quotable countries. However, the Denmark price-list row has status `Cost and list price missing`, with cost and list price absent.

This is a useful data inconsistency to demonstrate with source rows and a clear warning.

### 2. Export information — EP-1023

The product is listed as CircuitNova Power Management Unit 1023. Its product-level origin is NL and export class is EC-1. Multiple options exist, so product-level export attributes must remain distinct from option-level validity and quote eligibility.

### 3. Expired options still listed for sale

Initial inspection identified 86 electronics option keys and 107 home-appliance option keys for investigation. Check expiration using `product_validity.valid_to`, not the sales sheet's `valid_from`. Confirm the join and report option-level evidence.

### 4. Missing versus stale prices

Treat `Cost and list price missing` and `List price not refreshed` as different conditions. A stale record may contain numbers, but should not automatically be considered quote-ready.

## Intended Architecture

1. **Ingestion:** Read Excel sheets, standardize column names and identifiers, parse dates, preserve nulls.
2. **SQLite:** Store the source sheets as separate normalized tables for deterministic querying.
3. **Catalog tools:** Implement product lookup, price lookup, validity check, country eligibility, export attributes, and third-party-part lookup.
4. **Policy RAG:** Chunk and embed policy documents; retrieve relevant passages and cite them in answers.
5. **Agent:** Use Groq for tool orchestration and answer generation. Structured tool results and policy passages are the evidence.
6. **Streamlit:** Provide a simple question-and-answer interface with evidence/status display.
7. **Evaluation:** Test the four demonstration scenarios and verify grounded responses.

## Local Setup

The project is intended to run on Windows from:

```powershell
cd "E:\Philips Hackathon"
```

A virtual environment has been used. The following packages were previously confirmed importable:

- pandas
- numpy
- openpyxl
- streamlit
- langchain
- chromadb

Previously observed environment versions: Python 3.13.14, pip 26.3, Streamlit 1.67.0.

Keep API credentials in `.env`; do not commit the file or paste keys into source code.

## Project Structure

```text
E:\Philips Hackathon\
├── .venv\
├── data\
│   ├── raw\
│   │   ├── electronics_catalog.xlsx
│   │   └── home_appliances_catalog.xlsx
│   ├── processed\
│   └── database\
├── documents\
│   └── policies\
├── src\
│   ├── ingestion\
│   ├── database\
│   ├── rag\
│   ├── agents\
│   ├── tools\
│   └── evaluation\
├── vector_store\
├── tests\
├── app.py
├── prepare_data.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Prepare the Data

The `prepare_data.py` script was provided during the development conversation. It is intended to:

- Load the five sheets from both Excel workbooks
- Clean column names and text
- Normalize IDs and country-code capitalization
- Parse date fields
- Export cleaned CSV files to `data/processed/`
- Create `data/database/philips_catalog.db`
- Store the ten catalog sheets as separate SQLite tables

Run it from the project root:

```powershell
python prepare_data.py
```

Expected database tables:

- `electronics_products`
- `electronics_where_we_sell`
- `electronics_product_validity`
- `electronics_price_list`
- `electronics_third_party_parts`
- `home_appliances_products`
- `home_appliances_where_we_sell`
- `home_appliances_product_validity`
- `home_appliances_price_list`
- `home_appliances_third_party_parts`

**Do not assume the database exists until the script finishes successfully.**

## Immediate Development Plan

Given the limited hackathon preparation time, prioritize a working vertical slice:

1. Execute and verify data preparation.
2. Create deterministic query functions for the four demo scenarios.
3. Ingest and retrieve passages from the five policy documents.
4. Connect structured tools and policy retrieval to the Groq model.
5. Connect the flow to Streamlit.
6. Run the test prompts and prepare the demo narrative.

## Security

- Never commit `.env`.
- Never expose the Groq API key in frontend code, logs, screenshots, or README.
- Keep API calls on the backend.
- Return catalog evidence and policy citations with answers.

## Current Progress

**Completed / discussed:** workbook inspection, initial data profiling, join-risk analysis, realistic demo-case identification, local environment checks, and architecture planning.

**Pending verification:** successful execution of `prepare_data.py`, SQLite table verification, catalog query tools, policy indexing, agent integration, and a complete Streamlit demo.
