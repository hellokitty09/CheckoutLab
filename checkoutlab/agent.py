"""Bounded tool-calling loop for an OpenAI-compatible chat completions server."""

import json
import os
import urllib.request

from . import compare_offers


def tool(name, description, properties):
    return dict(type="function", function=dict(name=name, description=description, parameters=dict(
        type="object", properties=properties, required=list(properties), additionalProperties=False)))


def shop(query, catalog, card, budget, matcher, model, endpoint, discover=False, reasoning_effort=None):
    tools = [
        tool("list_products", "Read the available product IDs and exact variant names.", {}),
        tool("compare_offers", "Verify all listings for the exact requested product.", {
            "product": dict(type="string", enum=list(catalog["products"]))}),
    ]
    if discover:
        instruction = "First use list_products to discover the available IDs and titles."
    else:
        instruction = "Choose from this catalogue: " + json.dumps(catalog["products"])
        tools = tools[1:]
    messages = [
        dict(role="system", content=instruction + " Use compare_offers for the exact requested variant. "
             "Card and budget are supplied separately to the pricing tool. If the product is missing or "
             "ambiguous, ask for clarification without selecting a substitute."),
        dict(role="user", content=query),
    ]
    discovered = not discover
    for _ in range(5):
        available = tools[:1] if not discovered else [tools[-1]]
        payload = dict(model=model, temperature=0, messages=messages, tools=available)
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
            return {"status": "clarification_required", "message": message.get("content")}
        for call in calls:
            fn = call["function"]
            if fn["name"] == "list_products" and discover:
                discovered = True
                result = catalog["products"]
            elif fn["name"] == "compare_offers" and len(calls) == 1 and discovered:
                try:
                    product = json.loads(fn["arguments"])["product"]
                    return compare_offers(catalog, product, card, budget, matcher)
                except (ValueError, TypeError, KeyError):
                    result = {"error": "Choose one listed product ID."}
            else:
                result = {"error": "Select one exact product per comparison."}
            messages.append(dict(role="tool", tool_call_id=call["id"], content=json.dumps(result)))
    raise ValueError("Model reached its tool-call limit without selecting a product.")
