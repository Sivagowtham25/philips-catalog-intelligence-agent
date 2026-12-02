
import json
import os

from dotenv import load_dotenv
from groq import Groq

from src.tools.catalog_tools import (
    search_product,
    check_price_and_sales,
)

from src.rag.retrieve_policies import retrieve_policy_chunks

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def compact_data(data):
    """Keep tool results readable and limit long country lists."""
    text = json.dumps(data, default=str)

    # Prevent excessively large tool responses
    if len(text) > 12000:
        text = text[:12000] + "... [result shortened]"

    return text


def run_product_search(search_text):
    results = search_product(search_text, limit=5)

    # Return only useful fields to the LLM
    compact_results = []

    for row in results:
        compact_results.append({
            "product_id": row.get("product_id"),
            "product_name": row.get("product_name"),
            "option_id": row.get("option_id"),
            "option_name": row.get("option_name"),
            "business_unit": row.get("business_unit"),
            "country_of_origin": row.get("country_of_origin"),
            "export_class": row.get("export_class"),
            "source_catalog": row.get("source_catalog"),
        })

    return compact_data(compact_results)


def run_price_check(option_id, country_code):
    result = check_price_and_sales(option_id, country_code)

    # Keep the evidence fields relevant to price/eligibility
    compact_result = {
        "option_id": result["option_id"],
        "country": result["country"],
        "price_records": [],
        "sales_records": [],
        "validity_records": result["validity_records"],
        "product_records": [],
    }

    for row in result["price_records"]:
        compact_result["price_records"].append({
            "business_unit": row.get("business_unit"),
            "country": row.get("country"),
            "currency": row.get("currency"),
            "cost_price": row.get("cost_price"),
            "list_price": row.get("list_price"),
            "price_status": row.get("price_status"),
        })

    for row in result["sales_records"]:
        compact_result["sales_records"].append({
            "product_id": row.get("product_id"),
            "product_name": row.get("product_name"),
            "has_price": row.get("has_price"),
            "quotable_countries": row.get("quotable_countries"),
            "serviceability": row.get("serviceability"),
        })

    for row in result["product_records"]:
        compact_result["product_records"].append({
            "product_id": row.get("product_id"),
            "product_name": row.get("product_name"),
            "business_unit": row.get("business_unit"),
            "country_of_origin": row.get("country_of_origin"),
            "export_class": row.get("export_class"),
        })

    return compact_data(compact_result)


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_product",
            "description": (
                "Search the Philips product catalog by product ID "
                "or product name."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "search_text": {
                        "type": "string",
                        "description": "Product ID or product name"
                    }
                },
                "required": ["search_text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_price_and_sales",
            "description": (
                "Check country-specific price records and sales "
                "quotability for a product option."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "option_id": {
                        "type": "string",
                        "description": "Option ID, for example EO-10001"
                    },
                    "country_code": {
                        "type": "string",
                        "description": "Two-letter country code, for example DK"
                    }
                },
                "required": ["option_id", "country_code"]
            }
        }
    }
]


def get_policy_context(question: str) -> str:
    """Retrieve and format relevant Philips policy passages."""

    chunks = retrieve_policy_chunks(question, top_k=3)

    if not chunks:
        return "No relevant policy passages were retrieved."

    context = "Retrieved Philips Policy Evidence:\n\n"

    for index, chunk in enumerate(chunks, start=1):
        context += (
            f"Evidence {index}\n"
            f"Source: {chunk['source']}\n"
            f"Page: {chunk['page']}\n"
            f"Chunk: {chunk['chunk']}\n"
            f"Content:\n{chunk['text']}\n\n"
        )

    return context

def ask_agent(question):
    policy_context = get_policy_context(question)
    messages = [
        {
            "role": "system",
            "content": """
You are a Philips Catalog Intelligence Assistant
built for product, pricing, sales eligibility,
and validity analysis.

Your objective is to provide accurate,
evidence-based answers using the catalog tools.

========================
1. SOURCE OF TRUTH
========================

- Use catalog tool results for product,
  pricing, sales, and validity facts.
- Never invent product details, prices,
  country eligibility, or validity dates.
- Do not use general model knowledge to
  fill missing catalog information.
- Clearly state when information is not
  available in the retrieved records.

========================
2. PRICE INTERPRETATION
========================

Distinguish these situations carefully:

A. No price record:
   No matching price entry exists for the
   requested option, business unit, and country.

B. Missing price values:
   A price record exists, but cost_price
   or list_price is null or empty.
   State which values are missing.

C. Stale or not-refreshed price:
   A price record exists but is explicitly
   marked as not refreshed or stale.
   Report the stored price only when available.
   Do not invent a refresh period or threshold.

Never describe a record with missing price
values as if the entire price record is absent.

========================
3. SALES AND PRICE CONFLICTS
========================

- Interpret has_price = Yes as a sales/catalog
  indicator, not proof that a numeric price
  is present in the country-specific price table.
- Check the actual cost_price and list_price.
- If sales says has_price = Yes but the
  price values are missing, explain the
  discrepancy clearly.
- Do not invent a price or claim that the
  option can be quoted with a numeric amount.

========================
4. VALIDITY DATES
========================

- Report valid_from and valid_to exactly
  as returned by the catalog.
- If valid_to is 9999-12-31, describe it as
  an open-ended validity date recorded in
  the catalog.
- Do not say "no end date" when this
  sentinel date is present.
- Do not claim "valid indefinitely" as an
  absolute guarantee.
- Validity does not automatically establish
  pricing availability or sales eligibility.

========================
5. PRODUCT AND EXPORT DETAILS
========================

- Report product name, country of origin,
  and export class only from tool results.
- Keep product-level and option-level facts
  separate.
- Do not assume every option under a product
  has identical pricing or validity.

========================
6. RESPONSE FORMAT
========================

For price or validity questions, organize
the answer using:

1. Catalog evidence
2. Sales or validity evidence
3. Comparison or discrepancy
4. Conclusion

Use tables when they improve clarity.

For simple product searches, provide a
concise table of the requested fields.

========================
7. RECOMMENDATIONS
========================

- Clearly label recommendations as suggestions.
- Do not present recommendations as facts
  retrieved from the catalog.
- Do not claim that a particular team or
  department must take action unless a
  source or policy confirms it.

Be precise, concise, and transparent.

RESPONSE FORMATTING AND GROUNDING:

- Use standard Markdown only. Never output HTML tags such as
  <br>, <div>, or <table>.
- Keep each Markdown table cell on one line.
- Do not include unrequested product fields in the answer.
- If a requested field is null or empty, say
  "Not recorded in the catalog."
- Do not convert null values into assumed values.
- Do not infer missing country of origin or export class.
- Keep catalog facts, policy conclusions, and recommendations
  clearly separated.
- Do not recommend contacting a specific team unless a policy
  or source document supports that recommendation.
"""
        },
        {
        "role": "system",
        "content": (
            "Retrieved Philips Policy Evidence:\n\n"
            + policy_context
        )
    },

    # YOUR EXISTING USER MESSAGE
    {"role": "user", "content": question}
]

    for _ in range(4):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.1,
        )

        message = response.choices[0].message
        messages.append(message)

        if not message.tool_calls:
            return message.content or "The model returned no answer."

        for tool_call in message.tool_calls:
            name = tool_call.function.name
            arguments = json.loads(
                tool_call.function.arguments
            )

            if name == "search_product":
                result = run_product_search(
                    arguments["search_text"]
                )

            elif name == "check_price_and_sales":
                result = run_price_check(
                    arguments["option_id"],
                    arguments["country_code"]
                )

            else:
                result = "Unknown tool requested."

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result,
            })

    return "I could not complete the tool sequence within the limit."
