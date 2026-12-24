"""Bounded tool-calling loop for an OpenAI-compatible chat completions server."""

import json
import os
import urllib.request

from . import _words, compare_offers


def tool(name, description, properties):
    return dict(type="function", function=dict(name=name, description=description, parameters=dict(
        type="object", properties=properties, required=list(properties), additionalProperties=False)))


def shop(query, catalog, card, budget, matcher, model, endpoint, discover=False, reasoning_effort=None, vouchers=()):
    titles = {title: key for key, title in catalog["products"].items()}
    query_words = set(_words(query))
    explicit = {key for title, key in titles.items() if set(_words(title)) <= query_words}
    clarify = {"status": "clarification_required", "message": "Please specify one exact catalogue variant.",
               "products": catalog["products"]}
    tools = [
        tool("list_products", "Read the available product IDs and exact variant names.", {}),
        tool("compare_offers", "Verify all listings for the exact requested product.", {
            "product": dict(type="string", description="Select the requested full title, or unclear.", enum=[*titles, "unclear"])}),
    ]
    def selection_messages(products):
        return [
            dict(role="system", content="Choose from this catalogue: " + json.dumps(products)
                 + " Use compare_offers for the exact requested variant. Card, vouchers and budget are supplied "
                 "separately to the pricing tool. If the product is missing or ambiguous, select unclear."),
            dict(role="user", content=query),
        ]

    discovered = not discover
    if discover:
        messages = [dict(role="system", content="Use list_products to discover the catalogue."),
                    dict(role="user", content=query)]
    else:
        messages = selection_messages(catalog["products"])
    for _ in range(5):
        available = [tools[1] if discovered else tools[0]]
        payload = dict(model=model, temperature=0, messages=messages, tools=available, tool_choice="required")
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        headers = {"Content-Type": "application/json"}
        if key := os.environ.get("SHOP_API_KEY"):
            headers["Authorization"] = "Bearer " + key
        req = urllib.request.Request(endpoint, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=60) as response:
            message = json.load(response)["choices"][0]["message"]
        messages.append(message)
        calls = message.get("tool_calls", [])
        if not calls:
            return clarify
        for call in calls:
            fn = call["function"]
            if fn["name"] == "list_products" and not discovered and len(calls) == 1:
                discovered = True
                messages = selection_messages(catalog["products"])
                break
            elif fn["name"] == "compare_offers" and len(calls) == 1 and discovered:
                try:
                    product = json.loads(fn["arguments"])["product"]
                    if product == "unclear":
                        return clarify
                    product = titles.get(product, product)
                    if explicit and product not in explicit:
                        result = {"error": "The selected title does not match the named variant.", "named": [
                            catalog["products"][key] for key in sorted(explicit)]}
                        messages.append(dict(role="tool", tool_call_id=call["id"], content=json.dumps(result)))
                        continue
                    return compare_offers(catalog, product, card, budget, matcher, vouchers)
                except (ValueError, TypeError, KeyError):
                    result = {"error": "Choose one listed product ID."}
            else:
                result = {"error": "Select one exact product per comparison."}
            messages.append(dict(role="tool", tool_call_id=call["id"], content=json.dumps(result)))
    return clarify
