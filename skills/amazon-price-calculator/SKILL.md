---
name: amazon-price-calculator
description: Calculate Amazon selling prices, platform fees, and dynamic net profit targets in RMB for North America (15% fee) and Europe (30% fee) sites. Target profit scales automatically with hard cost (procurement + shipping): max(200 RMB, 70% of hard cost) to max(250 RMB, 100% of hard cost). Use whenever an employee provides procurement cost, shipping cost, target site, or an initial scraped price to check profitability or generate recommended selling prices.
---

# Amazon Price Calculator

Evaluate scraped selling prices and reverse-calculate recommended `.99` selling prices for North America (15% fee) and Europe (30% fee) Amazon sites with dynamic cost-scaled profit targets.

## When to Use

- Employee asks to price a product for Amazon US, Canada, Mexico, UK, or EU sites.
- Employee provides product procurement cost (RMB), shipping cost (RMB), and optional initial scraped selling price.
- Employee wants to verify whether an existing price meets the dynamic profit target.

## Dynamic Profit Rule

Let `Hard Cost = Procurement Cost (RMB) + Shipping Cost (RMB)`:

- **Hard Cost < 1000 RMB**: `max(200 RMB, 70% * Hard Cost)` to `max(250 RMB, 100% * Hard Cost)`
- **Hard Cost >= 1000 RMB (high-ticket items)**: `90% * Hard Cost` to `120% * Hard Cost`

Small low-cost items keep the 200 to 250 RMB floor, while higher-cost assemblies (such as a 596 RMB mirror assembly) automatically scale up to roughly 417 to 596 RMB net profit.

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
- Pass `--fx <rate>` or `--target-min` / `--target-max` only if the employee explicitly requests custom values.

## Output Format

Reply concisely in Chinese with:

1. **硬成本与动态目标净利区间**: Show procurement + shipping = hard cost and the automatically scaled profit target range.
2. **初始售价评估** (when provided): Revenue in RMB, platform fee, total cost, net profit, ROI, and pass/fail status.
3. **建议售价区间**: `.99`-rounded selling prices for the floor and upper target profit with full cost breakdown.

## Gotchas

- Never use a flat 200 RMB profit for high-cost items; always let `calc_price.py` scale the profit target from `cost + shipping`.
- Adjust default exchange rates, fee rates, or ROI ratios (`roi_min_ratio`, `roi_max_ratio`) anytime in `assets/pricing_config.json`.
