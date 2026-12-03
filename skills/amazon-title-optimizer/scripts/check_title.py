#!/usr/bin/env python3
"""
Validate Amazon auto-parts title (<=45 chars), short title (<=75 chars),
and optional 3 bullet points (exact count, Bullet 1 == full title, zero prohibited words,
plus automatic LED/RGB/Animation check for lighting products).
"""
import argparse
import json
import re
import sys

TITLE_LIMIT = 45
SHORT_LIMIT = 75

FORBIDDEN_PATTERNS = [
    r"\bperfect(?:ly)?\b",
    r"\bhigh[\s-]+performance\b",
    r"\bhigh(?:est)?[\s-]+standards?\b",
    r"\bstrict[\s-]+standards?\b",
    r"\bsuperior\b",
    r"\bbest\b",
    r"\bultimate\b",
    r"\bflawless(?:ly)?\b",
    r"\btop[\s-]+quality\b",
    r"\bpremium\b",
    r"\b100%\b",
    r"\bguaranteed?\b",
    r"\bwarranty\b",
    r"\bgenuine\b",
    r"\bauthentic\b",
    r"完美",
    r"高性能",
    r"高标准",
    r"最佳",
    r"顶级",
]

LIGHTING_TRIGGER_RE = re.compile(
    r"\b(?:light|lights|lamp|lamps|headlight|headlights|headlamp|headlamps|"
    r"taillight|taillights|taillamp|taillamps|fog\s*light|brake\s*light|"
    r"turn\s*signal|drl|bulb|bulbs|daytime\s*running)\b|车灯|大灯|尾灯|雾灯",
    re.IGNORECASE,
)

LIGHTING_FORBIDDEN_PATTERNS = [
    r"\bleds?\b",
    r"\brgbw?\b",
    r"\banimat(?:ion|ed|ing)\b",
    r"动画",
]


def compress_year_sequences(text):
    """Compress consecutive years like '2017 2018 2019' or '2017, 2018, 2019' into '2017-2019'."""
    pattern = re.compile(r"\b((?:19|20)\d{2})(?:(?:\s+|\s*[,/]\s*)((?:19|20)\d{2}))+\b")

    def repl(match):
        years = [int(y) for y in re.findall(r"(?:19|20)\d{2}", match.group(0))]
        if len(years) < 2:
            return match.group(0)
        # Group into consecutive runs (ascending)
        runs = []
        start = prev = years[0]
        for y in years[1:]:
            if y == prev + 1:
                prev = y
            elif y == prev:
                continue
            else:
                runs.append(f"{start}-{prev}" if prev > start else str(start))
                start = prev = y
        runs.append(f"{start}-{prev}" if prev > start else str(start))
        return " ".join(runs)

    return pattern.sub(repl, text)


def group_fitment_units(title_str):
    """Split on 'For ' boundaries. Keep a yearless model grouped with the next dated model only if a year follows."""
    parts = [p.strip() for p in re.split(r"(?=\bFor\s+)", title_str) if p.strip()]
    if len(parts) <= 2:
        return parts
    has_year_after_brand = any(re.search(r"\b(?:19|20)\d{2}\b", p) for p in parts[1:])
    if not has_year_after_brand:
        return parts

    groups = [parts[0]]
    buf = []
    for p in parts[1:]:
        buf.append(p)
        if re.search(r"\b(?:19|20)\d{2}\b", p):
            groups.append(" ".join(buf))
            buf = []
    if buf:
        groups.extend(buf)
    return groups


def auto_balance(title, short_title):
    """If title > 45 chars, move trailing fitment groups to the front of short_title."""
    t = compress_year_sequences(re.sub(r"\s+", " ", title.strip()))
    s = compress_year_sequences(re.sub(r"\s+", " ", short_title.strip()))

    if len(t) > TITLE_LIMIT:
        groups = group_fitment_units(t)
        kept = []
        overflow = []
        for g in groups:
            cand = " ".join(kept + [g])
            if len(cand) <= TITLE_LIMIT and not overflow:
                kept.append(g)
            else:
                overflow.append(g)
        if kept and overflow:
            t = " ".join(kept)
            s = (" ".join(overflow) + " " + s).strip()

    return t, s


def check_patterns(text, patterns):
    hits = []
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            hits.append(m.group(0))
    return hits


def main():
    parser = argparse.ArgumentParser(description="Validate Amazon title, short title, and 3 bullet points.")
    parser.add_argument("--title", required=True, help="Main fitment title (<=45 chars)")
    parser.add_argument("--short-title", required=True, help="Short product title + OE (<=75 chars)")
    parser.add_argument("--auto-fix", action="store_true", help="Automatically overflow excess fitment groups to short title")
    parser.add_argument("--is-lighting", action="store_true", help="Force lighting-product forbidden word check (LED/RGB/Animation)")
    parser.add_argument("--bullets", nargs="*", default=None, help="Optional 3 bullet points to validate")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    t, s = (auto_balance(args.title, args.short_title) if args.auto_fix else (compress_year_sequences(args.title.strip()), compress_year_sequences(args.short_title.strip())))
    ok_t = len(t) <= TITLE_LIMIT
    ok_s = len(s) <= SHORT_LIMIT
    all_ok = ok_t and ok_s

    combined_text = " ".join([t, s] + (args.bullets or []))
    is_lighting = args.is_lighting or bool(LIGHTING_TRIGGER_RE.search(combined_text))

    errors = []
    if is_lighting:
        for label, txt in [("标题", t), ("短标题", s)]:
            lhits = check_patterns(txt, LIGHTING_FORBIDDEN_PATTERNS)
            if lhits:
                errors.append(f"灯类产品{label}含禁用词: {', '.join(lhits)}")

    if args.bullets is not None:
        if len(args.bullets) != 3:
            errors.append(f"卖点数量必须为 3 条，当前 {len(args.bullets)} 条")
        if args.bullets:
            expected_b1 = f"{t} {s}".strip()
            if args.bullets[0].strip() != expected_b1:
                errors.append(f"第 1 条卖点必须与完整标题一致: {expected_b1}")
            for idx, b in enumerate(args.bullets, 1):
                hits = check_patterns(b, FORBIDDEN_PATTERNS)
                if hits:
                    errors.append(f"第 {idx} 条卖点含违禁/夸大词: {', '.join(hits)}")
                if is_lighting:
                    lhits = check_patterns(b, LIGHTING_FORBIDDEN_PATTERNS)
                    if lhits:
                        errors.append(f"灯类产品第 {idx} 条卖点含禁用词: {', '.join(lhits)}")

    if errors:
        all_ok = False

    payload = {
        "title": t,
        "title_len": len(t),
        "title_limit": TITLE_LIMIT,
        "title_ok": ok_t,
        "short_title": s,
        "short_title_len": len(s),
        "short_title_limit": SHORT_LIMIT,
        "short_title_ok": ok_s,
        "is_lighting": is_lighting,
        "errors": errors,
        "all_ok": all_ok,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"标题 ({len(t)}/{TITLE_LIMIT}) {'✅' if ok_t else '❌超长'}: {t}")
        print(f"短标题 ({len(s)}/{SHORT_LIMIT}) {'✅' if ok_s else '❌超长'}: {s}")
        if not errors:
            extra = "（含灯类禁用词检查）" if is_lighting else ""
            print(f"合规校验 ✅: 通过{extra}")
        else:
            for err in errors:
                print(f"合规校验 ❌: {err}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
