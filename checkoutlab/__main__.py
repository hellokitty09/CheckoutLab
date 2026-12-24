import argparse
from decimal import Decimal, InvalidOperation
import json
import os
from urllib.error import URLError

from . import compare_offers, load_catalog
from .agent import shop


def in_paise(value):
    try:
        scaled = Decimal(value) * 100
        if not scaled.is_finite() or scaled < 0 or scaled != scaled.to_integral_value():
            raise ValueError()
        return int(scaled)
    except (ValueError, InvalidOperation):
        raise argparse.ArgumentTypeError("Use a nonnegative INR amount with at most two decimals.")


def main():
    catalog = load_catalog()
    parser = argparse.ArgumentParser(description="Compare fixture listings, shipping and card offers in INR.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog")
    compare = commands.add_parser("compare")
    compare.add_argument("product", choices=catalog["products"])
    agent = commands.add_parser("ask")
    agent.add_argument("query")
    agent.add_argument("--discover", action="store_true", help="Discover product IDs in a separate tool round trip")
    agent.add_argument("--reasoning-effort", help="Optional effort setting supported by the model server")
    agent.add_argument("--model", required=True)
    agent.add_argument("--endpoint", default=os.getenv("SHOP_ENDPOINT", "http://localhost:8000/v1/chat/completions"))
    for command in (compare, agent):
        command.add_argument("--card", choices=["Lotus","Saffron"])
        command.add_argument("--budget", type=in_paise, help="Maximum delivered price in rupees")
        command.add_argument("--matcher", choices=["builtin","variantmatch"], default="builtin")
    args = parser.parse_args()
    try:
        if args.command == "catalog":
            result = catalog
        elif args.command == "compare":
            result = compare_offers(catalog, args.product, args.card, args.budget, args.matcher)
        else:
            result = shop(args.query, catalog, args.card, args.budget, args.matcher, args.model, args.endpoint, args.discover, args.reasoning_effort)
    except (URLError, OSError, ValueError, KeyError, ImportError) as error:
        parser.exit(1, f"checkoutlab: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
