**CheckoutLab — Autonomous Shopping Agent**

- Developed a tool-calling LLM agent to compare product listings across [X] shopping sources and calculate eligible discounts.
- Implemented deterministic offer verification, reducing incorrect price recommendations from [X]% to [Y]%.
- Evaluated [X] shopping tasks and optimised agent latency by [Y]%.

## Run a price comparison

Requires Python 3.10 or newer. The checkout demo ships with three fictional Indian shopping sources, five target variants and two simulated payment cards. Prices are reproducible snapshots. From the repository root run

```sh
python3 -m checkoutlab catalog
python3 -m checkoutlab compare orbit-blue --card Saffron --budget 15000
```

The second command selects Bazaar listing `B1`. Its ₹15,999 base price qualifies for 10% off, capped at ₹1,200. Delivery is free, so the total is ₹14,799. The JSON shows the arithmetic for each eligible listing and explains exclusions for listings tagged with the requested product. All returned amounts are integer paise.

## Ask the agent

Point the agent at a chat completions endpoint with tool calling. For a local Ollama server with the model already installed, run

```sh
python3 -m checkoutlab ask "Find Orbit One 128GB in blue" --card Saffron --budget 15000 \
  --endpoint http://localhost:11434/v1/chat/completions --model qwen3:1.7b
```

The shopper specifies card and budget using flags. The model selects a catalogue title, and Python checks the selection against any explicitly named variant. The pricing tool checks listing titles, stock, minimum spend, discount caps, shipping and the budget. The API returns the selected product and the verified quotes, or asks the shopper to clarify. A small catalogue travels in the initial prompt so the model can request a comparison in one round trip. Add `--discover` to measure the separate catalogue-lookup path. Set `SHOP_ENDPOINT` and, when required, `SHOP_API_KEY` to use your own service.

## Product verification and evaluation

The default verifier normalises the units, word order and colour aliases in the fixtures. To use the sibling matcher from a virtual environment, run

```sh
python3 -m pip install git+https://github.com/hellokitty09/VariantMatch.git
python3 -m checkoutlab compare sona --matcher variantmatch
python3 -m unittest discover -s tests -v
```

The quote rejects Direct listing `D2`, whose source tag says Sona Beat 2 but whose title says Beat 3. The multilingual evaluation suite includes this case and checks delivered prices against hand-labelled answers. [CartEval-IN](https://github.com/hellokitty09/CartEval-IN)

## Benchmark the agent

Run both tool-call paths on the same three requests for a capped card discount, a budget-qualified headset and a no-deal decision. Each path is scored against its expected listing and total. The report includes each response and its wall-clock latency.

```sh
python3 -m checkoutlab.benchmark --model qwen3:1.7b --reasoning-effort none --out latency.json
```

In a separate 12-case evaluation, the verified pricing engine selected the expected listing and price in all 12 cases. A sticker-price baseline using the same structured requests missed all 12. The cases deliberately exercise stock, variant, shipping or payment constraints. [Verified decisions](https://github.com/hellokitty09/CartEval-IN/blob/main/reports/checkoutlab.json) · [Sticker-price decisions](https://github.com/hellokitty09/CartEval-IN/blob/main/reports/sticker.json)

On one local Qwen 3 1.7B run, median response time across the three requests was 4.16 s with a separate discovery step and 1.89 s with the catalogue inline (55% lower). The two paths passed 2/3 and 3/3 cases respectively. Timings include clarification responses as well as successful quotes. [Per-request latency and outcomes](reports/qwen3-latency.json)

## Compare vouchers against a delivered budget

```sh
python3 -m checkoutlab basket sona nira --budget 2400 --voucher ALL100 --voucher BAZAAR12
```

Buying both items from Bazaar costs ₹2,549 before discounts and ₹140 to ship. The shop voucher takes ₹305.88 off the items, bringing the delivered basket to **₹2,383.12**. Buying the lowest-priced listing for each item separately misses this combination.

Pass each voucher you own with `--voucher`. The calculator compares all in-stock, exact listing combinations for one unit of each requested variant. It selects at most one voucher per basket. Platform vouchers can span stores. A shop voucher requires every item to come from the named shop. Eligibility uses the merchandise subtotal after card discounts, before shipping, and requires it to **exceed** the threshold. Percentage savings round down to paise and respect the cap. Shipping is charged per listing. The budget includes shipping and accepts an exact boundary match.

The same voucher flags work with `compare` and `ask` for individual products. Run `python3 -m checkoutlab catalog` to inspect the fixture rules. The threshold, store scope and fixed or capped-percentage cases draw on ShoppingBench’s voucher tasks. The pricing implementation and fixtures are CheckoutLab’s own. [ShoppingBench reference](https://github.com/yjwjy/ShoppingBench/tree/204dfba767cf849fe33535e42293e8973fb017ea)

## Ollama's original tool-calling example

[examples/ollama_tools.py](examples/ollama_tools.py) is a byte-for-byte copy of Ollama’s arithmetic example. Its upstream MIT notice is in [examples/ollama-LICENSE.txt](examples/ollama-LICENSE.txt). [Pinned upstream file](https://github.com/ollama/ollama-python/blob/93430ada283e8ea069ee157c749fd3985a6cda34/examples/tools.py)

To run that standalone example, start Ollama and make its `llama3.1` model available. Then run `python3 -m pip install ollama` in your virtual environment and `python3 examples/ollama_tools.py` from the repository root.
