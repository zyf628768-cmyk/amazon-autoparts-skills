#!/usr/bin/env python3
"""
Parse a YunExpress / China Post multi-sheet Excel rate card into compact JSON files
used by calc_shipping.py (zero third-party dependencies required at runtime).

Usage:
    python3 update_rates.py <path_to_excel.xlsx> [--out-dir ../assets]
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime

try:
    import openpyxl
except ImportError:
    print("Error: openpyxl is required to parse Excel files. Install with: pip install openpyxl", file=sys.stderr)
    sys.exit(1)


def clean_str(val):
    if val is None:
        return ""
    return re.sub(r"\s+", " ", str(val).strip())


def parse_float(val, default=0.0):
    if val is None:
        return default
    s = str(val).strip()
    if not s or s in ("/", "-", "--", "无"):
        return default
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group(0)) if m else default


def parse_weight_range(s):
    """Parse weight bracket strings like '0＜W≤0.1', '0.1<W<=0.2', '0-2'."""
    if not s:
        return None
    s = str(s).strip().replace(" ", "").replace("＜", "<").replace("≤", "<=").replace("＞", ">").replace("≥", ">=")
    m = re.match(r"^(\d+(?:\.\d+)?)<W<=(\d+(?:\.\d+)?)$", s, re.IGNORECASE)
    if m:
        return (float(m.group(1)), float(m.group(2)))
    m = re.match(r"^(\d+(?:\.\d+)?)<=W<=(\d+(?:\.\d+)?)$", s, re.IGNORECASE)
    if m:
        return (float(m.group(1)), float(m.group(2)))
    m = re.match(r"^(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)$", s)
    if m:
        return (float(m.group(1)), float(m.group(2)))
    return None


def infer_cargo_types(channel_name):
    """Infer supported cargo attributes from channel name."""
    name = channel_name
    if "化妆品" in name:
        return ["化妆品"]
    if "服装" in name:
        return ["服装"]
    if "特货" in name:
        return ["特货", "化妆品", "液体膏体粉末"]
    if "带电" in name:
        return ["带电", "普货"]
    if "普货" in name:
        return ["普货"]
    if "中国邮政" in name:
        return ["普货", "带电"]
    return ["普货"]


def infer_service_flags(channel_name, cat1, cat2):
    is_tracked = "平邮" not in channel_name
    is_island = "岛屿" in channel_name
    is_amz = "-AMZ" in channel_name.upper()
    is_bulky = ("大货" in channel_name) or ("中包" in channel_name)
    is_light = "轻小件" in channel_name
    speed_tier = "快速" if ("快速" in cat2 or "特快" in channel_name or "标快" in channel_name or "云选" in channel_name or "EMS" in channel_name) else "经济"
    return {
        "tracked": is_tracked,
        "island_special": is_island,
        "amz_special": is_amz,
        "bulky_special": is_bulky,
        "light_special": is_light,
        "speed_tier": speed_tier,
    }


def extract_volumetric_divisor(channel_name, notes_text):
    """Extract default volumetric divisor from channel name or notes."""
    if "18000" in channel_name or "/18000" in notes_text:
        return 18000
    if "中国邮政EMS" in channel_name:
        return 6000  # EMS: exempt under 3kg, /6000 for >=3kg
    if "中国邮政EUB" in channel_name or "中国邮政小包平邮" in channel_name:
        return 0  # Actual weight only
    if "轻小件" in channel_name and "免泡" in notes_text:
        return 8000
    # Look for default /8000 or /6000 in notes
    if "/8000" in notes_text:
        return 8000
    if "/6000" in notes_text:
        return 6000
    if "/5000" in notes_text:
        return 5000
    return 8000


def parse_channel_sheet(ws, sheet_name, meta):
    """Parse one channel sheet, supporting both per_kg and first_additional sub-tables."""
    rates = []
    notes_lines = []
    code = meta.get("code", "")
    effective = meta.get("effective", "")

    header_map = None
    pricing_mode = None  # 'per_kg' or 'first_add'
    in_notes = False

    for row in ws.iter_rows(values_only=True):
        vals = [clean_str(c) for c in row[:14]]
        if not any(vals):
            continue

        row_join = " ".join(v for v in vals if v)
        if not code and "产品代码：" in row_join:
            m = re.search(r"产品代码[：:]\s*([A-Za-z0-9_-]+)", row_join)
            if m:
                code = m.group(1)

        # Detect table header row
        if "国家/地区" in vals and any("重量" in v for v in vals):
            header_map = {}
            for idx, v in enumerate(vals):
                if "国家" in v:
                    header_map["country"] = idx
                elif "时效" in v:
                    header_map["transit"] = idx
                elif "分区" in v:
                    header_map["zone"] = idx
                elif "重量" in v:
                    header_map["weight"] = idx
                elif "进位制" in v:
                    header_map["step"] = idx
                elif "最低计费重" in v:
                    header_map["min_w"] = idx
                elif "运费" in v:
                    header_map["rate_kg"] = idx
                elif "挂号费" in v:
                    header_map["reg_fee"] = idx
                elif "首重" in v:
                    header_map["first_fee"] = idx
                elif "续重" in v:
                    header_map["add_fee"] = idx
                elif "处理费" in v:
                    header_map["handle_fee"] = idx
                elif "折扣" in v:
                    header_map["discount"] = idx
                elif "备注" in v:
                    header_map["remark"] = idx
            pricing_mode = "first_add" if "first_fee" in header_map else "per_kg"
            in_notes = False
            continue

        # Detect start of notes section
        if any(v.startswith("备注说明") or v.startswith("一、计费重量") or v.startswith("1.根据欧盟海关") for v in vals[:3]):
            in_notes = True

        if in_notes:
            if len(notes_lines) < 80:
                notes_lines.append(row_join[:300])
            continue

        if header_map and "country" in header_map and "weight" in header_map:
            country = vals[header_map["country"]]
            w_str = vals[header_map["weight"]]
            w_range = parse_weight_range(w_str)
            if country and w_range:
                remark = vals[header_map["remark"]] if "remark" in header_map and header_map["remark"] < len(vals) else ""
                if "不可达" in remark or "暂停" in remark:
                    continue
                transit = vals[header_map["transit"]] if "transit" in header_map else ""
                zone = vals[header_map["zone"]] if "zone" in header_map else ""
                step = parse_float(vals[header_map["step"]], 0.0) if "step" in header_map else 0.0
                min_w = parse_float(vals[header_map["min_w"]], 0.0) if "min_w" in header_map else 0.0
                discount = parse_float(vals[header_map["discount"]], 1.0) if "discount" in header_map else 1.0
                if discount <= 0:
                    discount = 1.0

                entry = {
                    "country": country,
                    "zone": zone,
                    "transit": transit,
                    "w_min": w_range[0],
                    "w_max": w_range[1],
                    "step": step,
                    "min_w": min_w,
                    "mode": pricing_mode,
                    "discount": discount,
                }
                if pricing_mode == "per_kg":
                    rate_kg = parse_float(vals[header_map["rate_kg"]], -1.0)
                    reg_fee = parse_float(vals[header_map["reg_fee"]], 0.0) if "reg_fee" in header_map else 0.0
                    if rate_kg < 0:
                        continue
                    entry["rate_kg"] = rate_kg
                    entry["reg_fee"] = reg_fee
                else:
                    first_fee = parse_float(vals[header_map["first_fee"]], -1.0)
                    add_fee = parse_float(vals[header_map["add_fee"]], 0.0)
                    handle_fee = parse_float(vals[header_map["handle_fee"]], 0.0) if "handle_fee" in header_map else 0.0
                    if first_fee < 0:
                        continue
                    entry["first_fee"] = first_fee
                    entry["add_fee"] = add_fee
                    entry["handle_fee"] = handle_fee
                if remark:
                    entry["remark"] = remark[:120]
                rates.append(entry)

    notes_text = "\n".join(notes_lines)
    vol_divisor = extract_volumetric_divisor(sheet_name, notes_text)
    flags = infer_service_flags(sheet_name, meta.get("cat1", ""), meta.get("cat2", ""))

    # Extract concise key highlights from notes
    has_eu_customs_note = "临时固定关税" in notes_text or "包裹处理费" in notes_text
    ems_pack_weight = 0.05 if "包材重0.05KG" in notes_text else 0.0
    ems_vol_threshold = 3.0 if "实重3KG以上计泡" in notes_text else 0.0

    return {
        "name": sheet_name,
        "code": code,
        "cat1": meta.get("cat1", ""),
        "cat2": meta.get("cat2", ""),
        "advantage": meta.get("advantage", ""),
        "effective": effective,
        "cargo_types": infer_cargo_types(sheet_name),
        "vol_divisor": vol_divisor,
        "pack_weight_kg": ems_pack_weight,
        "vol_threshold_kg": ems_vol_threshold,
        "eu_customs_fee_note": has_eu_customs_note,
        **flags,
        "rates": rates,
    }


def merge_numeric_ranges(ranges):
    """Compress list of (start_int, end_int, fee) into minimal merged intervals."""
    by_fee = defaultdict(list)
    for s, e, f in ranges:
        by_fee[f].append((s, e))
    merged = []
    for fee, ivs in by_fee.items():
        ivs.sort()
        cur_s, cur_e = ivs[0]
        for s, e in ivs[1:]:
            if s <= cur_e + 1:
                cur_e = max(cur_e, e)
            else:
                merged.append([cur_s, cur_e, fee])
                cur_s, cur_e = s, e
        merged.append([cur_s, cur_e, fee])
    merged.sort()
    return merged


def parse_size_sheet(wb):
    """Parse 尺寸表 into {channel_name: {country: {min, normal, surcharge_150}}}."""
    if "尺寸表" not in wb.sheetnames:
        return {}
    ws = wb["尺寸表"]
    sizes = defaultdict(dict)
    cur_channel = ""
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if i <= 2:
            continue
        vals = [clean_str(c) for c in row[:7]]
        if not any(vals):
            continue
        if vals[1]:
            cur_channel = vals[1]
        country = vals[2]
        if cur_channel and country:
            sizes[cur_channel][country] = {
                "min": vals[3],
                "normal": vals[4],
                "surcharge_150": vals[5] if len(vals) > 5 else "",
            }
    return dict(sizes)


def parse_remote_postcodes(wb):
    """Parse US, UK, EU bulky, EU medium remote postcode sheets into compact ranges."""
    remote = {
        "us_bulky": [],       # [start_int, end_int, fee]
        "us_express_unserviced": [],  # [start_int, end_int, 0]
        "uk_remote": [],      # [start_prefix, end_prefix, fee]
        "eu_bulky": {},       # country -> [[start_int, end_int, fee], ...]
        "eu_medium": {},      # country -> [[start_int, end_int, fee], ...]
    }

    # 1. 美国偏远邮编地区
    if "美国偏远邮编地区" in wb.sheetnames:
        ws = wb["美国偏远邮编地区"]
        bulky_raw = []
        exp_raw = []
        for i, row in enumerate(ws.iter_rows(values_only=True), 1):
            if i <= 3:
                continue
            vals = [clean_str(c) for c in row[:10]]
            # Left table: col 2 start, col 3 end, col 5 fee
            if len(vals) >= 6 and vals[2].isdigit() and vals[3].isdigit():
                bulky_raw.append((int(vals[2]), int(vals[3]), parse_float(vals[5], 40.0)))
            # Right table: col 8 start, col 9 end
            if len(vals) >= 10 and vals[8].isdigit() and vals[9].isdigit():
                exp_raw.append((int(vals[8]), int(vals[9]), 0.0))
        if bulky_raw:
            remote["us_bulky"] = merge_numeric_ranges(bulky_raw)
        if exp_raw:
            remote["us_express_unserviced"] = merge_numeric_ranges(exp_raw)

    # 2. 英国偏远地区邮编
    if "英国偏远地区邮编" in wb.sheetnames:
        ws = wb["英国偏远地区邮编"]
        for i, row in enumerate(ws.iter_rows(values_only=True), 1):
            if i <= 10:
                continue
            vals = [clean_str(c) for c in row[:6]]
            if len(vals) >= 6 and vals[1] == "英国" and vals[2]:
                remote["uk_remote"].append([vals[2].upper(), (vals[3] or vals[2]).upper(), parse_float(vals[5], 9.0)])

    # 3. 欧洲大货偏远邮编 & 欧洲中包偏远邮编
    for sname, key, default_fee in [("欧洲大货偏远邮编", "eu_bulky", 200.0), ("欧洲中包偏远邮编", "eu_medium", 140.0)]:
        if sname not in wb.sheetnames:
            continue
        ws = wb[sname]
        by_country = defaultdict(list)
        for i, row in enumerate(ws.iter_rows(values_only=True), 1):
            if i <= 1:
                continue
            vals = [clean_str(c) for c in row[:6]]
            if len(vals) >= 6 and vals[1] and vals[2]:
                s_digits = re.sub(r"\D", "", vals[2])
                e_digits = re.sub(r"\D", "", vals[3] or vals[2])
                if s_digits and e_digits:
                    by_country[vals[1]].append((int(s_digits), int(e_digits), parse_float(vals[5], default_fee)))
        remote[key] = {c: merge_numeric_ranges(rs) for c, rs in by_country.items()}

    return remote


def main():
    parser = argparse.ArgumentParser(description="Convert logistics Excel rate sheet to JSON assets.")
    parser.add_argument("excel_path", help="Path to the logistics Excel workbook (.xlsx)")
    parser.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "..", "assets"),
                        help="Output directory for JSON files")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    wb = openpyxl.load_workbook(args.excel_path, read_only=True, data_only=True)

    # Read catalog metadata
    catalog = {}
    if "报价总目录" in wb.sheetnames:
        ws_cat = wb["报价总目录"]
        for i, row in enumerate(ws_cat.iter_rows(values_only=True), 1):
            if i < 6:
                continue
            vals = [clean_str(c) for c in row[:9]]
            if len(vals) >= 5 and vals[1] in ("专线", "代理", "快递") and vals[3]:
                catalog[vals[3]] = {
                    "cat1": vals[1],
                    "cat2": vals[2],
                    "code": vals[4],
                    "advantage": vals[6] if len(vals) > 6 else "",
                    "effective": vals[7] if len(vals) > 7 else "",
                }

    channels = []
    for sname in wb.sheetnames:
        if sname in catalog or (sname.startswith("云途") or sname.startswith("中国邮政")):
            if "禁运" in sname or "偏远" in sname or "不可到" in sname:
                continue
            ch = parse_channel_sheet(wb[sname], sname, catalog.get(sname, {}))
            if ch["rates"]:
                channels.append(ch)

    sizes = parse_size_sheet(wb)
    remote = parse_remote_postcodes(wb)

    rates_payload = {
        "source_file": os.path.basename(args.excel_path),
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "channel_count": len(channels),
        "channels": channels,
        "size_limits": sizes,
    }

    rates_path = os.path.join(args.out_dir, "rates_data.json")
    remote_path = os.path.join(args.out_dir, "remote_postcodes.json")

    with open(rates_path, "w", encoding="utf-8") as f:
        json.dump(rates_payload, f, ensure_ascii=False, separators=(",", ":"))
    with open(remote_path, "w", encoding="utf-8") as f:
        json.dump(remote, f, ensure_ascii=False, separators=(",", ":"))

    total_rows = sum(len(c["rates"]) for c in channels)
    print(f"Extracted {len(channels)} channels ({total_rows} rate rows) -> {rates_path} ({os.path.getsize(rates_path)/1024:.1f} KB)")
    print(f"Extracted remote postcodes -> {remote_path} ({os.path.getsize(remote_path)/1024:.1f} KB)")
    print(f"  US bulky ranges: {len(remote['us_bulky'])}, US express unserviced: {len(remote['us_express_unserviced'])}, UK remote: {len(remote['uk_remote'])}")
    print(f"  EU bulky countries: {len(remote['eu_bulky'])}, EU medium countries: {len(remote['eu_medium'])}")


if __name__ == "__main__":
    main()
