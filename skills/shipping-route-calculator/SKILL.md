---
name: shipping-route-calculator
description: Calculate exact international shipping freight from the company YunExpress and China Post 72-sheet rate card and output the top 3 optimal shipping routes and prices. Use whenever an employee provides a customer address, destination country, postcode, parcel weight, dimensions, or cargo type (普货/带电/化妆品/服装/特货) to choose shipping routes.
---

# Shipping Route Calculator

Compute exact freight costs across all 36 YunExpress and China Post channels, check volumetric weight, size limits, and remote-area postcodes, and recommend the top 3 optimal routes.

## When to Use

- Employee pastes a customer shipping address (country and postcode) along with product weight and dimensions.
- Employee asks which logistics channel is cheapest, fastest, or best value for a destination.
- Employee needs to check whether a postcode triggers remote-area surcharges or requires an island/military line.

## Workflow

Never estimate freight costs by eye. Always run `scripts/calc_shipping.py` (uses Python standard library only):

```bash
python3 scripts/calc_shipping.py \
  --country "<Country>" \
  --postcode "<Postcode>" \
  --weight "<Weight_in_kg_or_g>" \
  --dims "<L*W*H_cm>" \
  --cargo "<普货|带电|化妆品|服装|特货>" \
  --item "<Product_Name_or_Title>" \
  --top 3
```

- Extract destination country and postcode automatically when the employee pastes a full customer address.
- Default `--cargo` to `普货` unless the employee specifies batteries (`带电`), cosmetics (`化妆品`), apparel (`服装`), or special liquids/powders (`特货`).
- Use `--sort balanced` when the employee wants cheapest + best value + fastest instead of lowest-price top 3 (`--sort cheapest`).
- Add `--include-untracked` only if the employee explicitly requests untracked postal options.

## Company Channel Selection Policy (Built into Script)

- **Mexico (墨西哥)**: Restricted exclusively to `云途全球精选专线挂号` channels. Other countries are strictly barred from selecting `全球精选专线挂号`.
- **Europe (欧洲)**: Prioritize `AMZ 欧洲专线` (`-AMZ`) channels first, then fill remaining top 3 slots by lowest total freight.
- **Other Countries (其他国家，如美国/加拿大/澳洲等)**: Prioritize `云途全球专线挂号（特惠普货/带电）` first; when the address is an island/remote/military postcode or exceeds standard limits, automatically fall back to island or bulky/postal channels.

## Output Format

Present the Markdown table returned by `scripts/calc_shipping.py` directly, highlighting the Top 3 channels, transit times, billable weight, surcharges, total RMB cost, and any EU customs or remote-area notes.

## Updating Rate Cards

When the freight forwarder sends a new Excel rate card, regenerate the JSON assets and commit to GitHub:

```bash
pip install openpyxl
python3 scripts/update_rates.py <new_rate_card.xlsx>
```

## Gotchas

- Always pass `--postcode` when available so remote-area surcharges (US bulky, UK, EU bulky/medium) and US island/military postcodes (Puerto Rico, Hawaii, Alaska, APO/FPO) are handled accurately.
- If the employee omits parcel weight, ask for the actual weight (and dimensions if bulky) rather than guessing; if giving an illustrative estimate, label it clearly as an estimate.
