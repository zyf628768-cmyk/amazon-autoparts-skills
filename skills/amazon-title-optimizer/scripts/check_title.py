#!/usr/bin/env python3
"""
Validate Amazon auto-parts title (<=45 chars), short title (<=75 chars),
and optional 3 bullet points (exact count, Bullet 1 == full title, zero prohibited/material/lighting words).
Auto-normalizes 'Mercedes-Benz' -> 'Benz' and compresses consecutive years (2017 2018 2019 -> 2017-2019).
"""
import argparse
import json
import os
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

MATERIAL_FORBIDDEN_PATTERNS = [
    r"\babs\b",
    r"\bplastics?\b",
    r"\bmaterials?\b",
    r"\bdurable\s+(?:material|plastic|metal|housing|construction|build|abs)\b",
    r"\bsturdy\s+(?:material|plastic|metal|abs)\b",
    r"\bpolycarbonate\b",
    r"\baluminum\b",
    r"\baluminium\b",
    r"\bstainless\s+steel\b",
    r"\brubber\b",
    r"\bsilicone\b",
    r"材质",
    r"耐用材质",
    r"塑料",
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


def normalize_brands(text):
    """Replace 'Mercedes-Benz' / 'Mercedes Benz' / 'Mercedes-' with 'Benz'."""
    text = re.sub(r"\bMercedes[\s-]+Benz\b", "Benz", text, flags=re.IGNORECASE)
    text = re.sub(r"\bMercedes-\b", "", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def compress_year_sequences(text):
    """Compress consecutive years like '2017 2018 2019' into '2017-2019'."""
    pattern = re.compile(r"\b((?:19|20)\d{2})(?:(?:\s+|\s*[,/]\s*)((?:19|20)\d{2}))+\b")

    def repl(match):
        years = [int(y) for y in re.findall(r"(?:19|20)\d{2}", match.group(0))]
        if len(years) < 2:
            return match.group(0)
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
    t = compress_year_sequences(normalize_brands(title))
    s = compress_year_sequences(normalize_brands(short_title))

    if len(t) > TITLE_LIMIT:
        groups = group_fitment_units(t)
        kept, overflow = [], []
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


def extract_vehicle_terms(title, short_title):
    """Extract brand/model names following 'For ' in Title/Short Title to enforce 'For <Model>' in bullets."""
    combined = f"{title} {short_title}"
    terms = []
    # Match 'For <Word(s)>' up to next 'For ', year, or common product words
    for m in re.finditer(r"\bFor\s+([A-Za-z0-9][A-Za-z0-9\-]*(?:\s+[A-Za-z0-9][A-Za-z0-9\-]*)?)", combined):
        seg = m.group(1).strip()
        # Strip trailing year if captured
        seg = re.sub(r"\s+(?:19|20)\d{2}(?:-(?:19|20)\d{2})?$", "", seg).strip()
        if seg and len(seg) >= 2 and seg.lower() not in ("the", "car", "auto", "front", "rear", "left", "right"):
            terms.append(seg)
            first_tok = seg.split()[0]
            if len(first_tok) >= 2 and first_tok not in terms:
                terms.append(first_tok)
    # Deduplicate preserving order
    seen, out = set(), []
    for x in terms:
        if x.lower() not in seen:
            seen.add(x.lower())
            out.append(x)
    return out


def check_missing_for_prefix(bullet_text, vehicle_terms):
    """Return any vehicle brand/model mentioned in bullet_text without 'For ' directly before it."""
    missing = []
    for term in vehicle_terms:
        for m in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", bullet_text, re.IGNORECASE):
            prefix = bullet_text[:m.start()]
            if not re.search(r"\bFor\s+$", prefix, re.IGNORECASE):
                if term not in missing:
                    missing.append(term)
    return missing


def load_risk_words():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "risk_words.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f).get("risk_words", [])


def check_risk_words(text, risk_words):
    """Case-insensitive boundary-aware scan against all words from 风险词.xlsx."""
    hits = []
    for w in risk_words:
        # Allow hyphen/space equivalence for phrases like high-quality / high quality
        esc = re.escape(w.strip()).replace(r"\-", r"[\s-]+").replace(r"\ ", r"\s+")
        left = r"(?<![A-Za-z0-9])" if re.match(r"^[A-Za-z0-9]", w) else ""
        right = r"(?![A-Za-z0-9])" if re.search(r"[A-Za-z0-9]$", w) else ""
        if re.search(left + esc + right, text, re.IGNORECASE):
            hits.append(w)
    return hits


def check_patterns(text, patterns):
    hits = []
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            hits.append(m.group(0))
    return hits


def main():
    parser = argparse.ArgumentParser(description="Validate Amazon title, short title, and 3 bullet points.")
    parser.add_argument("--title", required=True)
    parser.add_argument("--short-title", required=True)
    parser.add_argument("--auto-fix", action="store_true")
    parser.add_argument("--is-lighting", action="store_true")
    parser.add_argument("--bullets", nargs="*", default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    t, s = (auto_balance(args.title, args.short_title) if args.auto_fix else (
        compress_year_sequences(normalize_brands(args.title)),
        compress_year_sequences(normalize_brands(args.short_title)),
    ))
    ok_t = len(t) <= TITLE_LIMIT
    ok_s = len(s) <= SHORT_LIMIT
    all_ok = ok_t and ok_s

    combined_text = " ".join([t, s] + (args.bullets or []))
    is_lighting = args.is_lighting or bool(LIGHTING_TRIGGER_RE.search(combined_text))

    risk_words = load_risk_words()
    errors = []
    for label, txt in [("标题", t), ("短标题", s)]:
        rhits = check_risk_words(txt, risk_words)
        if rhits:
            errors.append(f"{label}含风险词表禁用词: {', '.join(rhits)}")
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
                rhits = check_risk_words(b, risk_words)
                if rhits:
                    errors.append(f"第 {idx} 条卖点含风险词表禁用词: {', '.join(rhits)}")
                if idx >= 2:
                    mhits = check_patterns(b, MATERIAL_FORBIDDEN_PATTERNS)
                    if mhits:
                        errors.append(f"第 {idx} 条卖点含禁用材质描述: {', '.join(mhits)}")
                    vterms = extract_vehicle_terms(t, s)
                    miss_for = check_missing_for_prefix(b, vterms)
                    if miss_for:
                        errors.append(f"第 {idx} 条卖点中车型/品牌前缺少 For: {', '.join(miss_for)}")
                if is_lighting:
                    lhits = check_patterns(b, LIGHTING_FORBIDDEN_PATTERNS)
                    if lhits:
                        errors.append(f"灯类产品第 {idx} 条卖点含禁用词: {', '.join(lhits)}")

    if errors:
        all_ok = False

    payload = {
        "title": t, "title_len": len(t), "title_limit": TITLE_LIMIT, "title_ok": ok_t,
        "short_title": s, "short_title_len": len(s), "short_title_limit": SHORT_LIMIT, "short_title_ok": ok_s,
        "is_lighting": is_lighting, "errors": errors, "all_ok": all_ok,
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
