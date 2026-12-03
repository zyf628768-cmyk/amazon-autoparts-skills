---
name: amazon-title-optimizer
description: Rewrite scraped Amazon auto-parts product titles into compliant two-part titles (Title <=45 chars, Short Title <=75 chars) and generate exactly 3 compliant Amazon bullet points without prohibited hype words. Use whenever an employee pastes an original product title to optimize, shorten, split, format, or generate listing bullet points for Amazon.
---

# Amazon Title Optimizer

Convert raw scraped auto-parts titles into compliant two-part Amazon titles while preserving every fitment model, year range, and OE number within strict character limits, and generate exactly 3 objective, compliant English bullet points.

## When to Use

- Employee pastes a raw or competitor auto-parts title and asks to rewrite or optimize it for Amazon.
- Employee asks to split a long title into Title (<=45 chars) and Short Title (<=75 chars) and generate 3 compliant bullet points (卖点).

## Workflow

Follow `references/title_rules.md`:

1. Extract the brand, all compatible models and years, the core product type name (removing redundant synonym spam), and all OE numbers from the original title.
2. Build **Title** in the format `For <Brand> For <Model> <Years>` (max 45 characters including spaces). Always compress consecutive listed years into a range (e.g. `2017 2018 2019` -> `2017-2019`).
3. Build **Short Title** in the format `<Product Type> <OE Numbers>` (omit OE numbers if none exist; max 75 characters including spaces).
4. Keep every model and every OE number. If the fitment section exceeds 45 characters, overflow trailing complete `For <Model> <Years>` units to the front of Short Title.
5. Draft **exactly 3 English bullet points (卖点)** in plain, objective language:
   - **Bullet 1**: The exact complete rewritten title combining Title and Short Title (`<Title> <Short Title>`).
   - **Bullet 2**: Core material, structure, and durability feature specific to this auto part.
   - **Bullet 3**: Core functional role and direct-replacement installation feature specific to this auto part.
   - **Strictly forbidden words**: Never use hype, superlative, or prohibited terms such as `perfect`, `perfectly`, `high performance`, `high standard`, `strict standard`, `superior`, `best`, `ultimate`, `flawless`, `top quality`, `premium`, `100%`, `guaranteed`, `warranty`, `genuine`, `authentic` (or Chinese equivalents: 完美、高性能、高标准、最佳、顶级).
   - **Lighting products rule (灯类产品)**: For headlights, tail lights, fog lights, DRL, turn signals, lamps, or bulbs, always remove `LED`, `RGB`, `RGBW`, `Animation`, `Animated`, and `动画` from Title, Short Title, and all 3 bullet points.
6. Run the validation script to verify character limits, bullet count, Bullet 1 exact match, and zero forbidden words:

```bash
python3 scripts/check_title.py \
  --title "<Title>" \
  --short-title "<Short Title>" \
  --auto-fix \
  --bullets "<Bullet 1>" "<Bullet 2>" "<Bullet 3>"
```

## Output Format

Reply concisely in Chinese with the English listing text ready to copy:

- **标题 (X/45)**: `<Title>`
- **短标题 (Y/75)**: `<Short Title>`
- **卖点（共 3 条）**:
  1. `<Title> <Short Title>`
  2. `<Feature Bullet 2 in English>`
  3. `<Feature Bullet 3 in English>`

## Gotchas

- Always generate **exactly 3** bullet points, never 5 or more.
- Bullet 1 must be the full rewritten title (`<Title> <Short Title>`) verbatim.
- Keep Bullets 2 and 3 factual and understated; if `check_title.py` flags any prohibited word, rewrite and re-run until it passes.
- Fix obvious single-character scraping typos in model names (such as `Toyotaes` -> `Toyota`, `Versav` -> `Versa`) and note the fix briefly.
