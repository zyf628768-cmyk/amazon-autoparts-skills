---
name: amazon-title-optimizer
description: Rewrite Amazon auto-parts titles into compliant Title (<=45 chars) + Short Title (<=75 chars) and 3 English bullet points. Use whenever an employee pastes a product title to rewrite, optimize, or generate bullet points.
---

# Amazon Title Optimizer

Fast mode: do NOT read `references/` unless an edge case arises. Run `scripts/check_title.py` once and reply directly with zero filler.

## Rules

- **Title (<=45 chars)**: `For <Brand> For <Model> <Years>`.
  - `Mercedes-Benz` -> `Benz` (delete `Mercedes-`).
  - Compress consecutive years: `2017 2018 2019` -> `2017-2019`.
  - Keep ALL models and OE numbers; if Title > 45 chars, move trailing `For <Model> <Years>` units to the front of Short Title.
- **Short Title (<=75 chars)**: `<Product Type> <OE Numbers>` (omit OE if none).
- **Lighting items**: Remove `LED`, `RGB`, `RGBW`, `Animation`, `Animated`, `动画` from Title, Short Title, and all bullets.
- **Exactly 3 English Bullets**:
  1. Verbatim `<Title> <Short Title>`.
  2. Functional role / compatibility feature of this part.
  3. Direct replacement / installation / fitment reminder feature.
  - **Forbidden**: No hype words (`perfect`, `high performance`, `high standard`, `best`, `top quality`, `100%`, `guaranteed`, `warranty`, `genuine`). No material descriptions (`ABS`, `plastic`, `durable material`, `metal`, `rubber`, `aluminum`, `polycarbonate`, etc.).

## Execute & Output

```bash
python3 scripts/check_title.py --title "<Title>" --short-title "<Short Title>" --auto-fix --bullets "<B1>" "<B2>" "<B3>"
```

Reply concisely:
- **标题 (X/45)**: `<Title>`
- **短标题 (Y/75)**: `<Short Title>`
- **卖点（3 条）**: `1.` / `2.` / `3.`
