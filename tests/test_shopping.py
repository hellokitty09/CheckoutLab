import io
import json
import unittest
from unittest.mock import patch

from checkoutlab import compare_offers, load_catalog
from checkoutlab.agent import shop


def call(name, **args):
    msg = {"role": "assistant", "content": None, "tool_calls": [
        {"id":"test", "type":"function","function":{"name":name,"arguments":json.dumps(args)}}]}
    return io.BytesIO(json.dumps({"choices":[{"message":msg}]}).encode())


class ShopTests(unittest.TestCase):
    def test_price_shipping_cap_and_limit(self):
        cat = load_catalog()
        best = compare_offers(cat, "orbit-blue", "Saffron", 1479900)
        self.assertEqual((best["listing_id"], best["total_paise"]), ("B1", 1479900))
        self.assertIsNone(compare_offers(cat, "orbit-blue", "Saffron", 1479899)["listing_id"])
        self.assertEqual(compare_offers(cat, "orbit-blue")["total_paise"], 1544800)

    def test_source_error_stock_and_minimum(self):
        cat = load_catalog()
        self.assertEqual(compare_offers(cat, "sona")["rejected"]["D2"], "different variant")
        result = compare_offers(cat, "nira", "Saffron")
        self.assertEqual(result["rejected"]["M4"], "out of stock")
        self.assertEqual(result["total_paise"], 69500)

    def test_discovery_costs_one_extra_round_trip(self):
        for discover in (True, False):
            responses = [call("list_products")] if discover else []
            responses.append(call("compare_offers", product="orbit-blue"))
            with patch("urllib.request.urlopen", side_effect=responses) as endpoint:
                quote = shop("Orbit One Blue 128GB", load_catalog(), "Saffron", None,
                             "builtin", "example", "http://localhost", discover)
            self.assertEqual(quote["total_paise"], 1479900)
            self.assertEqual(endpoint.call_count, 2 if discover else 1)

    def test_wrong_model_selection_cannot_override_explicit_variant(self):
        responses = [call("compare_offers", product="orbit-black"),
                     call("compare_offers", product="Sona Beat 2 Black")]
        with patch("urllib.request.urlopen", side_effect=responses):
            quote = shop("Compare Sona Beat 2 Black", load_catalog(), "Lotus", 180000,
                         "builtin", "example", "http://localhost")
        self.assertEqual((quote["target_title"], quote["listing_id"]), ("Sona Beat 2 Black", "M3"))
