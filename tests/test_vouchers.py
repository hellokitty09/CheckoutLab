import unittest
from unittest.mock import patch

from checkoutlab import compare_basket, compare_offers, load_catalog
from checkoutlab.agent import shop
from test_shopping import call


class VoucherTests(unittest.TestCase):
    def test_budget_includes_shipping_and_optimal_store_combination(self):
        cat = load_catalog()
        result = compare_basket(cat, ["sona", "nira"], budget_paise=238312, vouchers=["ALL100","BAZAAR12"])
        self.assertEqual([q["listing_id"] for q in result["items"]], ["B3","B4"])
        self.assertEqual((result["total_paise"],result["voucher_discount_paise"]), (238312,30588))
        self.assertIsNone(compare_basket(cat, ["sona","nira"], budget_paise=238311,
                                         vouchers=["BAZAAR12"])["total_paise"])

    def test_mixed_basket_and_strict_threshold(self):
        cat = load_catalog()
        result = compare_basket(cat, ["orbit-black","nira"], vouchers=["ALL100","BAZAAR12"])
        self.assertEqual(result["voucher"], "ALL100")
        cat["vouchers"]["ALL100"]["threshold_paise"] = 189900
        quotes = compare_offers(cat, "sona", vouchers=["ALL100"])["quotes"]
        self.assertIsNone(next(q for q in quotes if q["listing_id"] == "B3")["voucher"])
        self.assertEqual(next(q for q in quotes if q["listing_id"] == "M3")["voucher"], "ALL100")

    def test_card_then_voucher_cap_and_agent_tool(self):
        with patch("urllib.request.urlopen", return_value=call("compare_offers", product="orbit-blue")):
            best = shop("Orbit One 128GB Blue", load_catalog(), "Saffron", 1319900,
                        "builtin", "test", "http://localhost", vouchers=["ALL100","BAZAAR12"])
        self.assertEqual(best["listing_id"], "B1")
        self.assertEqual(best["quotes"][0]["voucher_discount_paise"], 160000)
        self.assertEqual(best["total_paise"], 1319900)
