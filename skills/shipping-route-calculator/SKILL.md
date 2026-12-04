---
name: shipping-route-calculator
description: Calculate exact international shipping freight from the company YunExpress/China Post rate card and output top 3 optimal routes. Use whenever an employee gives a customer country/address/postcode, weight, dimensions, or cargo type.
---

# Shipping Route Calculator

Fast mode: run `scripts/calc_shipping.py` directly in 1 step and output the Markdown table concisely with zero filler. Never estimate freight manually.

## Built-in Company Policy

- **Mexico**: ONLY `云途全球精选专线挂号`; barred for all other countries.
- **Europe**: Prioritize `AMZ 欧洲专线 (-AMZ)` first.
- **Other countries**: Prioritize `云途全球专线挂号（特惠普货/带电）`; auto-fallback to island/bulky/postal lines when needed.
- Auto-checks all 36 channels' exact volumetric divisors (中包 `/12000`, 大货 `/18000`, 常规 `/8000`, 服装免泡), 127 size rules, 32k unserviced postcodes, AU zones, remote postcodes, and prohibited items.

## Execute & Output

```bash
python3 scripts/calc_shipping.py --country "<Country>" --weight "<kg_or_g>" [--dims "<L*W*H>"] [--postcode "<Zip>"] [--cargo "<普货|带电|化妆品|服装|特货>"] [--item "<Product>"] --top 3
```

Return the route table and any warnings directly without long commentary. Update rates with `python3 scripts/update_rates.py <new.xlsx>`.
