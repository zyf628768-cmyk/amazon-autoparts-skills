---
name: amazon-price-calculator
description: Calculate Amazon selling prices, platform fees, and net profit in RMB for North America (15% fee) and Europe (30% fee) sites targeting 200-250 RMB net profit. Use whenever an employee provides procurement cost, shipping cost, target site, or an initial scraped price to check profitability or generate recommended selling prices.
---

# Amazon Price Calculator

Evaluate scraped selling prices and reverse-calculate recommended `.99` selling prices for North America (15% fee) and Europe (30% fee) Amazon sites to hit the 200 to 250 RMB net profit target.

## When to Use

- Employee asks to price a product for Amazon US, Canada, Mexico, UK, or EU sites.
- Employee provides product procurement cost (RMB), shipping cost (RMB), and optional initial scraped selling price.
- Employee wants to verify whether an existing price meets the 200 to 250 RMB net profit floor.

## Workflow

Never calculate selling prices mentally. Always run `scripts/calc_price.py` (uses Python standard library only) and consult `references/pricing_rules.md`:

```bash
python3 scripts/calc_price.py \
  --site "<US|CA|MX|EU|DE|FR|IT|ES|NL|UK>" \
  --cost <procurement_rmb> \
  --shipping <shipping_rmb> \
  --initial-price <optional_scraped_price>
```

- North America (`US`, `CA`, `MX`) defaults to 15% platform fee (`US` default FX `6.7`).
- Europe (`EU`, `DE`, `FR`, `IT`, `ES`, `NL`, `UK`) defaults to 30% platform fee (`EU` default FX `7.6`, `UK` `8.8`).
- Pass `--fx <rate>` or `--target-min` / `--target-max` whenever the employee overrides default values.

## Output Format

Reply concisely in Chinese with:

1. **初始售价评估** (when provided): revenue in RMB, platform fee, total cost, net profit, and pass/fail status against the 200 RMB floor.
2. **建议售价区间**: `.99`-rounded selling prices for 200 RMB (floor) and 250 RMB (target high) net profit with full cost breakdown.

## Gotchas

- Always verify the destination site first so Europe orders use 30% fee rather than North America's 15% fee.
- Adjust default exchange rates or fee rates anytime in `assets/pricing_config.json`.
