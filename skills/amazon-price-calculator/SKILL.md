---
name: amazon-price-calculator
description: Calculate Amazon selling prices and dynamic net profit in RMB for North America (15% fee) and Europe (30% fee). Use whenever an employee gives procurement cost, shipping cost, target site, or scraped price.
---

# Amazon Price Calculator

Fast mode: do NOT read `references/`. Run `scripts/calc_price.py` directly in 1 step and output the concise result with zero filler.

## Rules (Built into Script)

- North America (`US`/`CA`/`MX`): 15% fee. Europe (`EU`/`DE`/`FR`/`IT`/`ES`/`NL`/`UK`): 30% fee.
- Hard Cost = `cost + shipping` (RMB):
  - `< 1000 RMB`: target profit `max(200, 70% * Hard Cost)` to `max(250, 100% * Hard Cost)`.
  - `>= 1000 RMB`: target profit `90% * Hard Cost` to `120% * Hard Cost`.

## Execute & Output

```bash
python3 scripts/calc_price.py --site "<US|EU|UK|...>" --cost <rmb> --shipping <rmb> [--initial-price <price>]
```

Output the script result concisely in Chinese (no extra preamble).
