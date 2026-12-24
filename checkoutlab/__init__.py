"""Compare offers in INR. All stored and returned amounts are integer paise."""

import json
import re
from pathlib import Path

from .vouchers import best_basket, best_voucher, voucher_options


def load_catalog():
    return json.loads(Path(__file__).with_name("catalog.json").read_text())


def _words(title):
    title = re.sub(r"(?<=\d)\s+(gb|ml)\b", r"\1", title.casefold())
    for alias, color in [("navy blue", "blue"), ("midnight black", "black")]:
        title = title.replace(alias, color)
    return sorted(re.findall(r"\w+", title))


def verify_title(expected, actual, matcher="builtin"):
    if matcher == "variantmatch":
        from variantmatch import compare
        return compare(expected, actual)["exact"]
    if matcher != "builtin":
        raise ValueError(f"Unknown matcher: {matcher}")
    return bool(expected.strip()) and _words(expected) == _words(actual)


def price(listing, card=None):
    base = listing["price_paise"]
    offer = listing["offer"]
    discount = 0
    if offer and offer["card"] == card and base >= offer["minimum_paise"]:
        discount = min(base, base * offer["percent"] // 100, offer["cap_paise"])
    return dict(base_paise=base, shipping_paise=listing["shipping_paise"],
                discount_paise=discount, total_paise=base - discount + listing["shipping_paise"])


def compare_offers(catalog, product, card=None, budget_paise=None, matcher="builtin", vouchers=()):
    options = voucher_options(catalog, vouchers)
    target = catalog["products"][product]
    quotes = []
    rejected = {}
    for source, listings in catalog["sources"].items():
        for row in listings:
            if row["product"] != product:
                continue
            reason = None
            if not row["in_stock"]:
                reason = "out of stock"
            elif not verify_title(target, row["title"], matcher):
                reason = "different variant"
            quote = price(row, card)
            if options:
                code, saving = best_voucher([dict(source=source, **quote)], options)
                quote.update(voucher=code, voucher_discount_paise=saving,
                             total_paise=quote["total_paise"] - saving)
            if not reason and budget_paise is not None and quote["total_paise"] > budget_paise:
                reason = "over budget"
            if reason:
                rejected[row["id"]] = reason
            else:
                quotes.append(dict(listing_id=row["id"], source=source, title=row["title"], **quote))
    quotes.sort(key=lambda row: (row["total_paise"], row["listing_id"]))
    best = quotes[0] if quotes else {"listing_id": None, "total_paise": None}
    return dict(product=product, target_title=target, listing_id=best["listing_id"], total_paise=best["total_paise"], currency="INR",
                quotes=quotes, rejected=rejected)

def compare_basket(catalog, products, card=None, budget_paise=None, matcher="builtin", vouchers=()):
    """Buy one unit of each requested variant and redeem at most one owned voucher."""
    if not products or len(products) != len(set(products)):
        raise ValueError("Select one or more distinct product IDs for a basket.")
    options = voucher_options(catalog, vouchers)
    choices = [compare_offers(catalog, product, card=card, matcher=matcher)["quotes"]
               for product in products]
    return best_basket(choices, options, budget_paise)
