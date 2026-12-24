"""Single-use voucher selection for a basket of verified, card-adjusted quotes."""

from itertools import product as combinations


def voucher_options(catalog, codes):
    rules = catalog.get("vouchers", {})
    unknown = set(codes) - rules.keys()
    if unknown:
        raise ValueError("Unknown voucher: " + ", ".join(sorted(unknown)))
    return [(code, rules[code]) for code in sorted(set(codes))]


def best_voucher(items, options):
    best_code, best_saving = None, 0
    if not options:
        return best_code, best_saving
    sources = {item["source"] for item in items}
    subtotal = sum(item["base_paise"] - item["discount_paise"] for item in items)
    for code, rule in options:
        if rule["source"] is not None and sources != {rule["source"]}:
            continue
        if subtotal <= rule["threshold_paise"]:
            continue
        if "fixed_paise" in rule:
            saving = rule["fixed_paise"]
        else:
            saving = min(subtotal * rule["percent"] // 100, rule["cap_paise"])
        saving = min(subtotal, saving)
        if saving > best_saving:
            best_code, best_saving = code, saving
    return best_code, best_saving


def best_basket(choices, options, budget_paise):
    best = None
    best_key = None
    for items in combinations(*choices):
        code, saving = best_voucher(items, options)
        delivered = sum(item["total_paise"] for item in items) - saving
        if budget_paise is not None and delivered > budget_paise:
            continue
        key = (delivered, tuple(item["listing_id"] for item in items))
        if best_key is None or key < best_key:
            best_key = key
            best = dict(items=list(items), voucher=code, voucher_discount_paise=saving,
                        total_paise=delivered, currency="INR")
    if best is None:
        return dict(items=[], voucher=None, voucher_discount_paise=0, total_paise=None, currency="INR")
    return best
