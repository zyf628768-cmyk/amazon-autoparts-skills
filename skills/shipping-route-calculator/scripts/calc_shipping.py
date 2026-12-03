#!/usr/bin/env python3
"""
Zero-dependency logistics route & shipping cost calculator.
Integrates all 36 rate sheets + 尺寸表 + 不可到地区清单 + 澳大利亚分区邮编 +
美/英/欧/日/韩偏远邮编 + 禁运品清单校验.
"""
import argparse
import bisect
import json
import math
import os
import re
import sys

COUNTRY_ALIASES = {
    "us": "美国", "usa": "美国", "united states": "美国", "america": "美国", "美国": "美国",
    "uk": "英国", "gb": "英国", "united kingdom": "英国", "britain": "英国", "england": "英国", "英国": "英国",
    "de": "德国", "germany": "德国", "deutschland": "德国", "德国": "德国",
    "fr": "法国", "france": "法国", "法国": "法国",
    "it": "意大利", "italy": "意大利", "意大利": "意大利",
    "es": "西班牙", "spain": "西班牙", "西班牙": "西班牙",
    "ca": "加拿大", "canada": "加拿大", "加拿大": "加拿大",
    "mx": "墨西哥", "mexico": "墨西哥", "墨西哥": "墨西哥",
    "au": "澳大利亚", "australia": "澳大利亚", "澳洲": "澳大利亚", "澳大利亚": "澳大利亚",
    "jp": "日本", "japan": "日本", "日本": "日本",
    "nl": "荷兰", "netherlands": "荷兰", "荷兰": "荷兰",
    "be": "比利时", "belgium": "比利时", "比利时": "比利时",
    "pl": "波兰", "poland": "波兰", "波兰": "波兰",
    "se": "瑞典", "sweden": "瑞典", "瑞典": "瑞典",
    "at": "奥地利", "austria": "奥地利", "奥地利": "奥地利",
    "ch": "瑞士", "switzerland": "瑞士", "瑞士": "瑞士",
    "ie": "爱尔兰", "ireland": "爱尔兰", "爱尔兰": "爱尔兰",
    "pt": "葡萄牙", "portugal": "葡萄牙", "葡萄牙": "葡萄牙",
    "dk": "丹麦", "denmark": "丹麦", "丹麦": "丹麦",
    "fi": "芬兰", "finland": "芬兰", "芬兰": "芬兰",
    "no": "挪威", "norway": "挪威", "挪威": "挪威",
    "cz": "捷克", "czech": "捷克", "捷克": "捷克",
    "hu": "匈牙利", "hungary": "匈牙利", "匈牙利": "匈牙利",
    "ro": "罗马尼亚", "romania": "罗马尼亚", "罗马尼亚": "罗马尼亚",
    "gr": "希腊", "greece": "希腊", "希腊": "希腊",
    "nz": "新西兰", "new zealand": "新西兰", "新西兰": "新西兰",
    "sg": "新加坡", "singapore": "新加坡", "新加坡": "新加坡",
    "kr": "韩国", "south korea": "韩国", "korea": "韩国", "韩国": "韩国",
    "br": "巴西", "brazil": "巴西", "巴西": "巴西",
    "sa": "沙特", "saudi arabia": "沙特", "沙特": "沙特",
    "ae": "阿联酋", "uae": "阿联酋", "阿联酋": "阿联酋",
    "il": "以色列", "israel": "以色列", "以色列": "以色列",
    "za": "南非", "south africa": "南非", "南非": "南非",
    "cl": "智利", "chile": "智利", "智利": "智利",
    "my": "马来西亚", "malaysia": "马来西亚", "马来西亚": "马来西亚",
    "th": "泰国", "thailand": "泰国", "泰国": "泰国",
    "vn": "越南", "vietnam": "越南", "越南": "越南",
    "ph": "菲律宾", "philippines": "菲律宾", "菲律宾": "菲律宾",
}

EU_COUNTRIES = {
    "德国", "法国", "意大利", "西班牙", "荷兰", "比利时", "波兰", "瑞典",
    "奥地利", "爱尔兰", "葡萄牙", "丹麦", "芬兰", "捷克", "匈牙利",
    "罗马尼亚", "希腊", "斯洛伐克", "斯洛文尼亚", "保加利亚", "克罗地亚",
    "爱沙尼亚", "拉脱维亚", "立陶宛", "卢森堡", "马耳他", "塞浦路斯"
}

CARGO_ALIASES = {
    "普货": "普货", "general": "普货", "normal": "普货",
    "带电": "带电", "battery": "带电", "电": "带电", "内置电": "带电", "配套电": "带电",
    "化妆品": "化妆品", "cosmetics": "化妆品",
    "服装": "服装", "apparel": "服装", "clothing": "服装",
    "特货": "特货", "special": "特货", "液体": "特货", "膏体": "特货", "粉末": "特货",
}


def normalize_country(raw):
    return COUNTRY_ALIASES.get(raw.strip().lower(), raw.strip())


def normalize_cargo(raw):
    return CARGO_ALIASES.get(raw.strip().lower(), raw.strip())


def parse_weight_kg(raw, unit="kg"):
    s = str(raw).strip().lower()
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(kg|g|lb|lbs)?$", s)
    if not m:
        raise ValueError(f"无法解析重量: {raw}")
    val = float(m.group(1))
    u = m.group(2) or unit.lower()
    if u == "g":
        return val / 1000.0
    if u in ("lb", "lbs"):
        return val * 0.45359237
    return val


def parse_dims_cm(raw):
    if not raw:
        return None
    nums = re.findall(r"\d+(?:\.\d+)?", str(raw))
    if len(nums) != 3:
        raise ValueError(f"尺寸格式应为 长*宽*高(cm)，例如 45*12*8，当前输入: {raw}")
    return sorted([float(x) for x in nums], reverse=True)


def is_us_island_or_military(postcode):
    if not postcode:
        return False
    digits = re.sub(r"\D", "", str(postcode))[:5]
    if len(digits) < 5:
        return False
    z = int(digits)
    return (600 <= z <= 999) or (9000 <= z <= 9999) or (96200 <= z <= 96899) or (99500 <= z <= 99999)


def lookup_numeric_range(ranges, code_int):
    if not ranges:
        return None
    starts = [r[0] for r in ranges]
    idx = bisect.bisect_right(starts, code_int) - 1
    if idx >= 0 and ranges[idx][0] <= code_int <= ranges[idx][1]:
        return ranges[idx][2]
    return None


def check_prohibited_item(item_text, country, prohibited_db):
    """Return (hard_blocks: list[str], warnings: list[str])."""
    if not item_text or not prohibited_db:
        return [], []
    text_low = item_text.lower()
    hard_blocks = []
    warnings = []

    def match_kw(kw):
        kw_low = kw.lower()
        if re.search(r"[a-z]", kw_low):
            return bool(re.search(r"\b" + re.escape(kw_low) + r"\b", text_low))
        return kw_low in text_low

    for rule in prohibited_db.get("global_hard_block", []):
        hits = [kw for kw in rule["keywords"] if match_kw(kw)]
        if hits:
            hard_blocks.append(f"{rule['category']}（命中: {', '.join(hits)}）")

    for rule in prohibited_db.get("country_specific", {}).get(country, []):
        hits = [kw for kw in rule["keywords"] if match_kw(kw)]
        if hits:
            hard_blocks.append(f"{rule['category']}（命中: {', '.join(hits)}）")

    for rule in prohibited_db.get("auto_parts_warnings", []):
        hits = [kw for kw in rule["keywords"] if match_kw(kw)]
        if hits:
            warnings.append(f"{rule['category']}（命中: {', '.join(hits)}）")

    return hard_blocks, warnings


def check_unserviced_postcode(channel_name, country, postcode, remote_db):
    """Check 不可到地区清单 (32,112 rows)."""
    if not postcode:
        return False, ""
    pc_clean = re.sub(r"[\s-]", "", str(postcode).strip().upper())
    digits = re.sub(r"\D", "", pc_clean)

    # Numeric ranges check
    num_by_ch = remote_db.get("unserviced_num", {}).get(channel_name, {})
    if country in num_by_ch and digits:
        chk_digits = digits[:5] if country == "美国" and len(digits) >= 5 else digits
        if lookup_numeric_range(num_by_ch[country], int(chk_digits)) is not None:
            return True, f"邮编 {postcode} 在【不可到地区清单】中"

    # String prefix/range check (e.g. UK/CA alphanumeric)
    str_by_ch = remote_db.get("unserviced_str", {}).get(channel_name, {})
    if country in str_by_ch:
        outward = str(postcode).strip().upper().split()[0]
        for s_str, e_str in str_by_ch[country]:
            if pc_clean.startswith(s_str) or outward == s_str or (len(outward) == len(s_str) and s_str <= outward <= e_str and outward[:2] == s_str[:2]):
                return True, f"邮编 {postcode} 在【不可到地区清单】中"

    return False, ""


def resolve_australia_zone(channel_name, postcode, remote_db):
    """Resolve 1区/2区/3区 from 澳大利亚分区邮编."""
    if not postcode:
        return ""
    digits = re.sub(r"\D", "", str(postcode))
    if not digits:
        return ""
    z = int(digits[:4])
    au_zones = remote_db.get("au_zones", {})
    if "区域专线" in channel_name:
        group = "group_c"
    elif any(k in channel_name for k in ("特货", "轻小件", "标快")):
        group = "group_a"
    else:
        group = "group_b"
    zone = lookup_numeric_range(au_zones.get(group, []), z)
    return zone or ""


def check_remote_surcharge(channel_name, country, postcode, remote_db):
    """Return (surcharge_rmb, note, blocked_bool)."""
    if not postcode:
        return 0.0, "", False

    # 0. Check 不可到地区清单 first
    unserviced, un_note = check_unserviced_postcode(channel_name, country, postcode, remote_db)
    if unserviced:
        return 0.0, un_note, True

    pc = str(postcode).strip().upper()
    digits = re.sub(r"\D", "", pc)

    if country == "美国" and len(digits) >= 5:
        z = int(digits[:5])
        if is_us_island_or_military(pc):
            if "岛屿" in channel_name or "中国邮政" in channel_name:
                return 0.0, "支持美属岛屿/偏远/军事地址", False
            return 0.0, "美国偏远岛屿/军事地址不可达", True
        if "大货18000" in channel_name:
            fee = lookup_numeric_range(remote_db.get("us_bulky", []), z)
            if fee is not None and fee > 0:
                return fee, f"美国大货偏远邮编附加费 +{fee:.0f} RMB", False
        if "特快" in channel_name:
            if lookup_numeric_range(remote_db.get("us_express_unserviced", []), z) is not None:
                return 0.0, "美国特快偏远邮编暂不服务", True

    if country == "英国":
        outward = pc.split()[0] if " " in pc else pc[:4]
        for s_pref, e_pref, fee in remote_db.get("uk_remote", []):
            if outward.startswith(s_pref) or (s_pref <= outward <= e_pref and outward[:2] == s_pref[:2]):
                if "云途" in channel_name and "岛屿" not in channel_name:
                    return fee, f"英国偏远邮编附加费 +{fee:.0f} RMB", False

    if country in EU_COUNTRIES and digits:
        z = int(digits)
        if "大货18000" in channel_name:
            fee = lookup_numeric_range(remote_db.get("eu_bulky", {}).get(country, []), z)
            if fee is not None and fee > 0:
                return fee, f"欧洲大货偏远邮编附加费 +{fee:.0f} RMB", False
        if "中包" in channel_name:
            fee = lookup_numeric_range(remote_db.get("eu_medium", {}).get(country, []), z)
            if fee is not None and fee > 0:
                return fee, f"欧洲中包偏远邮编附加费 +{fee:.0f} RMB", False

    if country == "日本" and len(digits) >= 7:
        region = lookup_numeric_range(remote_db.get("jp_remote", []), int(digits[:7]))
        if region:
            if "岛屿" in channel_name or "中国邮政" in channel_name or "日本黑猫" in channel_name:
                return 0.0, f"支持日本{region}偏远邮编", False
            return 0.0, f"日本{region}偏远邮编不可达(建议走岛屿专线/日本黑猫)", True

    if country == "韩国" and len(digits) >= 5:
        if lookup_numeric_range(remote_db.get("kr_remote", []), int(digits[:5])) is not None:
            if "云途全球专线挂号（特惠" in channel_name:
                return 0.0, "韩国偏远地区不可达", True

    return 0.0, "", False


def fits_dim_rule(dims, rule):
    if not rule:
        return False
    L, W, H = dims
    if "box" in rule:
        bL, bW, bH = rule["box"]
        if L > bL or W > bW or H > bH:
            return False
    if "max_l" in rule and L > rule["max_l"]:
        return False
    if "max_sum" in rule and (L + W + H) > rule["max_sum"]:
        return False
    if "max_girth" in rule and (L + 2 * (W + H)) > rule["max_girth"]:
        return False
    return True


def check_size_surcharge_or_block(channel_name, country, dims, size_limits):
    """Check 尺寸表 exact rule first, then channel-specific rules."""
    if not dims:
        return 0.0, "", False
    L, W, H = dims
    girth_sum = L + W + H
    girth_2wh = L + 2 * (W + H)

    # 1. Exact 尺寸表 match (covers 127 channel-country entries including AU, NO, CA, JP, MX, BR, ZA, SG, MY, TH, IL, etc.)
    ch_sizes = size_limits.get(channel_name, {}) if size_limits else {}
    if country in ch_sizes:
        entry = ch_sizes[country]
        norm = entry.get("normal")
        sur = entry.get("surcharge_150")
        if norm and fits_dim_rule(dims, norm):
            return 0.0, "", False
        if sur and fits_dim_rule(dims, sur):
            return 150.0, f"超标准尺寸({norm['raw'] if norm else ''})加收 +150 RMB", False
        if norm:
            return 0.0, f"超尺寸表限制({norm['raw']})", True

    # 2. Channel-level rules for 大货18000 / 中包 / 轻小件 / 邮政 / 常规云途
    if "大货18000" in channel_name:
        if country == "美国":
            if L > 240 or girth_2wh > 320:
                return 0.0, "超美国大货最大尺寸(L≤240且L+2(W+H)≤320)", True
            if L >= 120 or W >= 76 or girth_2wh >= 265:
                return 150.0, "超标尺寸加收 +150 RMB", False
        elif country == "英国":
            if L >= 180 or girth_2wh >= 420:
                return 0.0, "超英国大货最大尺寸(L<180且L+2(W+H)<420)", True
        elif country in ("法国", "西班牙"):
            if L >= 200 or girth_2wh >= 300:
                return 0.0, f"超{country}大货最大尺寸(L<200且L+2(W+H)<300)", True
            if L >= 175:
                fee = 350.0 if country == "西班牙" else 200.0
                return fee, f"超长附加费 +{fee:.0f} RMB", False
        elif country in ("卢森堡", "罗马尼亚", "瑞典", "斯洛文尼亚", "荷兰", "拉脱维亚", "匈牙利", "爱尔兰", "斯洛伐克", "丹麦", "捷克", "保加利亚", "比利时", "奥地利", "葡萄牙", "希腊", "波兰", "爱沙尼亚", "芬兰", "立陶宛"):
            if L >= 175 or girth_2wh >= 300:
                return 0.0, f"超{country}大货尺寸限制(L<175且L+2(W+H)<300)", True
        else:
            if L >= 250 or girth_2wh >= 330:
                return 0.0, "超大货最大尺寸(L<250且L+2(W+H)<330)", True
            if L >= 175 or girth_2wh >= 300:
                return 150.0, "超长附加费 +150 RMB", False
        return 0.0, "", False

    if "中包" in channel_name:
        if country == "美国":
            if L >= 76 or girth_2wh >= 265:
                return 0.0, "超美国中包尺寸限制(L<76cm且L+2(W+H)<265cm)", True
        elif country in ("法国", "克罗地亚", "斯洛文尼亚", "比利时"):
            if L >= 100 or girth_sum >= 150:
                return 0.0, f"超{country}中包尺寸限制(L<100且L+W+H<150cm)", True
        elif country == "西班牙":
            if L >= 120 or girth_sum >= 210:
                return 0.0, "超西班牙中包尺寸限制(L<120且L+W+H<210cm)", True
        elif country == "葡萄牙":
            if L >= 80 or girth_sum > 180:
                return 0.0, "超葡萄牙中包尺寸限制(L<80且L+W+H≤180cm)", True
        elif country == "爱尔兰":
            if L >= 208 or girth_2wh > 325:
                return 0.0, "超爱尔兰中包尺寸限制(L<208且L+2(W+H)≤325cm)", True
        elif country == "荷兰":
            if L > 80 or W > 60 or H > 50:
                return 0.0, "超荷兰中包尺寸限制(80×60×50cm)", True
        elif country == "奥地利":
            if L > 100 or W > 60 or H > 60:
                return 0.0, "超奥地利中包尺寸限制(100×60×60cm)", True
        elif country == "匈牙利":
            if L > 110 or W > 60 or H > 60:
                return 0.0, "超匈牙利中包尺寸限制(110×60×60cm)", True
        elif country == "斯洛伐克":
            if L >= 175 or girth_2wh > 300:
                return 0.0, "超斯洛伐克中包尺寸限制(L<175且L+2(W+H)≤300cm)", True
        elif country == "瑞士":
            if L > 60 or W > 60 or H > 60:
                return 0.0, "超瑞士中包尺寸限制(60×60×60cm)", True
        else:
            if L > 119 or W > 49 or H > 39:
                return 0.0, "超中包尺寸限制(119×49×39cm)", True
        return 0.0, "", False

    if "轻小件" in channel_name:
        if L > 45 or girth_sum > 90:
            return 0.0, "超轻小件尺寸限制", True
        return 0.0, "", False

    if "中国邮政EUB" in channel_name or "中国邮政小包平邮" in channel_name:
        if L > 60 or girth_sum > 90:
            return 0.0, "超邮政小包/EUB尺寸限制(单边≤60且三边和≤90)", True
        return 0.0, "", False

    if "中国邮政EMS" in channel_name or "中国邮政E特快" in channel_name:
        if L > 105 or girth_sum > 170:
            return 0.0, "超EMS/E特快尺寸限制(单边≤105且三边和≤170)", True
        return 0.0, "", False

    if "云途" in channel_name:
        if country == "美国":
            if L > 68 or W > 43 or H > 43:
                return 0.0, "超常规专线尺寸(≤68×43×43cm，建议选大货/中包)", True
            if L > 55 or W > 40 or H > 35:
                return 150.0, "超常规尺寸(55×40×35)加收 +150 RMB", False
        else:
            if L > 60 or W > 40 or H > 35:
                return 0.0, "超常规专线尺寸(≤60×40×35cm，建议选大货/中包)", True
    return 0.0, "", False


def compute_billable_weight(channel, country, actual_kg, dims):
    ch_name = channel.get("name", "")
    w = actual_kg + channel.get("pack_weight_kg", 0.0)
    divisor = channel.get("vol_divisor", 8000)
    vol_kg = 0.0
    if dims and divisor > 0:
        if "轻小件" in ch_name and country == "日本":
            eff_div = 0
        elif "平邮" in ch_name and country == "美国":
            eff_div = 0
        elif "中包" in ch_name:
            eff_div = 8000 if country == "日本" else 12000
        elif divisor == 8000:
            if country == "日本":
                eff_div = 9000
            elif country in ("新加坡", "马来西亚", "泰国", "越南", "哥伦比亚"):
                eff_div = 5000
            elif country in ("新西兰", "巴西", "智利", "南非"):
                eff_div = 6000
            else:
                eff_div = 8000
        else:
            eff_div = divisor

        if eff_div > 0:
            vol_kg = (dims[0] * dims[1] * dims[2]) / float(eff_div)
            vol_thresh = channel.get("vol_threshold_kg", 0.0)
            if vol_thresh > 0 and actual_kg < vol_thresh and country not in ("朝鲜", "哈萨克斯坦"):
                vol_kg = 0.0
            elif ("中包" in ch_name and country == "加拿大") and vol_kg < 2.0 * actual_kg:
                vol_kg = 0.0
            elif ("轻小件" in ch_name and country == "澳大利亚") and vol_kg < 2.0 * actual_kg:
                vol_kg = 0.0
            elif divisor == 8000 and country in ("加拿大", "新西兰") and vol_kg < 2.0 * actual_kg:
                vol_kg = 0.0

    billable = max(w, vol_kg)
    return billable, vol_kg


def calc_bracket_cost(entry, billable_kg):
    min_w = entry.get("min_w", 0.0)
    step = entry.get("step", 0.0)
    eff_w = max(billable_kg, min_w) if min_w > 0 else billable_kg
    if step > 0:
        eff_w = math.ceil(eff_w / step) * step

    discount = entry.get("discount", 1.0)
    if entry["mode"] == "per_kg":
        base = eff_w * entry["rate_kg"] + entry.get("reg_fee", 0.0)
        return base * discount, eff_w
    else:
        unit = step if step > 0 else 0.5
        if eff_w <= unit:
            raw = entry["first_fee"]
        else:
            extra_steps = math.ceil((eff_w - unit) / unit)
            raw = entry["first_fee"] + extra_steps * entry["add_fee"]
        raw += entry.get("handle_fee", 0.0)
        return raw * discount, eff_w


def parse_transit_days(transit_str):
    nums = [int(x) for x in re.findall(r"\d+", str(transit_str or ""))]
    if not nums:
        return 99.0
    return sum(nums[:2]) / float(len(nums[:2]))


def find_routes(country, weight_kg, dims=None, postcode="", cargo="普货", item_name="",
                include_untracked=False, top_n=3, sort_mode="cheapest", assets_dir=None):
    if assets_dir is None:
        assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

    with open(os.path.join(assets_dir, "rates_data.json"), "r", encoding="utf-8") as f:
        rates_db = json.load(f)
    with open(os.path.join(assets_dir, "remote_postcodes.json"), "r", encoding="utf-8") as f:
        remote_db = json.load(f)
    prohibited_path = os.path.join(assets_dir, "prohibited_items.json")
    prohibited_db = json.load(open(prohibited_path, "r", encoding="utf-8")) if os.path.exists(prohibited_path) else {}

    country_cn = normalize_country(country)
    cargo_cn = normalize_cargo(cargo)
    size_limits = rates_db.get("size_limits", {})

    hard_blocks, item_warnings = check_prohibited_item(item_name, country_cn, prohibited_db)
    if hard_blocks:
        return {
            "query": {
                "country": country_cn, "postcode": postcode, "actual_kg": round(weight_kg, 3),
                "dims_cm": dims, "cargo": cargo_cn, "item_name": item_name, "sort_mode": sort_mode,
            },
            "source_file": rates_db.get("source_file", ""),
            "prohibited_blocks": hard_blocks,
            "item_warnings": item_warnings,
            "total_eligible_channels": 0,
            "top_routes": [],
            "skipped_count": 0,
        }

    candidates = []
    skipped = []

    for ch in rates_db["channels"]:
        if not include_untracked and not ch.get("tracked", True):
            continue
        supported = ch.get("cargo_types", ["普货"])
        if cargo_cn not in supported:
            continue
        if cargo_cn == "普货" and "带电" in ch["name"]:
            continue

        # Company routing policy
        is_global_select = "全球精选专线挂号" in ch["name"]
        if country_cn == "墨西哥":
            if not is_global_select:
                skipped.append((ch["name"], "墨西哥仅限走云途全球精选专线挂号"))
                continue
        else:
            if is_global_select:
                skipped.append((ch["name"], "全球精选专线挂号仅限墨西哥使用"))
                continue

        rem_fee, rem_note, rem_blocked = check_remote_surcharge(ch["name"], country_cn, postcode, remote_db)
        if rem_blocked:
            skipped.append((ch["name"], rem_note))
            continue

        size_fee, size_note, size_blocked = check_size_surcharge_or_block(ch["name"], country_cn, dims, size_limits)
        if size_blocked:
            skipped.append((ch["name"], size_note))
            continue

        billable_kg, vol_kg = compute_billable_weight(ch, country_cn, weight_kg, dims)
        matched_entries = [r for r in ch["rates"] if r["country"] == country_cn]
        if not matched_entries:
            continue

        # Australia postcode zone matching
        target_zone = ""
        if country_cn == "澳大利亚" and postcode:
            target_zone = resolve_australia_zone(ch["name"], postcode, remote_db)
            if target_zone:
                zoned = [r for r in matched_entries if r.get("zone") == target_zone]
                if zoned:
                    matched_entries = zoned

        best_for_channel = None
        for r in matched_entries:
            if r["w_min"] < billable_kg <= r["w_max"] or (billable_kg == 0 and r["w_min"] == 0):
                base_cost, eff_w = calc_bracket_cost(r, billable_kg)
                total_cost = round(base_cost + rem_fee + size_fee, 2)
                notes = [x for x in (rem_note, size_note) if x]
                if r.get("zone"):
                    notes.append(f"分区:{r['zone']}")
                if country_cn in EU_COUNTRIES and ch.get("eu_customs_fee_note"):
                    notes.append("欧盟清关代收3€关税+2€处理费/Item")
                rec = {
                    "channel": ch["name"],
                    "code": ch["code"],
                    "speed_tier": ch.get("speed_tier", "经济"),
                    "tracked": ch.get("tracked", True),
                    "transit": r.get("transit", ""),
                    "avg_days": parse_transit_days(r.get("transit", "")),
                    "actual_kg": round(weight_kg, 3),
                    "vol_kg": round(vol_kg, 3),
                    "billable_kg": round(eff_w, 3),
                    "vol_divisor": ch.get("vol_divisor", 8000),
                    "base_cost_rmb": round(base_cost, 2),
                    "surcharge_rmb": round(rem_fee + size_fee, 2),
                    "total_cost_rmb": total_cost,
                    "notes": "；".join(notes),
                    "advantage": ch.get("advantage", ""),
                }
                if best_for_channel is None or rec["total_cost_rmb"] < best_for_channel["total_cost_rmb"]:
                    best_for_channel = rec

        if best_for_channel:
            candidates.append(best_for_channel)

    EUROPE_REGION = EU_COUNTRIES | {"英国"}
    def priority_rank(c):
        ch_name = c["channel"]
        if country_cn == "墨西哥":
            return 0
        if country_cn in EUROPE_REGION:
            return 0 if "-AMZ" in ch_name.upper() else 1
        if "云途全球专线挂号（特惠" in ch_name:
            return 0
        return 1

    for c in candidates:
        c["priority_tier"] = priority_rank(c)
        if c["priority_tier"] == 0:
            pref_label = "墨西哥指定渠道" if country_cn == "墨西哥" else ("欧洲AMZ优先" if country_cn in EUROPE_REGION else "默认优先渠道")
            c["notes"] = f"{pref_label}；{c['notes']}" if c["notes"] else pref_label

    candidates.sort(key=lambda x: (x["priority_tier"], x["total_cost_rmb"], x["avg_days"]))

    if sort_mode == "balanced" and len(candidates) > 3:
        selected, used = [], set()
        selected.append({**candidates[0], "tag": "首选推荐"})
        used.add(candidates[0]["channel"])
        fastest = sorted(candidates, key=lambda x: (x["avg_days"], x["total_cost_rmb"]))[0]
        if fastest["channel"] not in used:
            selected.append({**fastest, "tag": "时效最快"})
            used.add(fastest["channel"])
        for c in candidates:
            if len(selected) >= top_n:
                break
            if c["channel"] not in used:
                selected.append({**c, "tag": "备选优选"})
                used.add(c["channel"])
        results = selected[:top_n]
    else:
        results = [{**c, "tag": f"TOP {i+1}"} for i, c in enumerate(candidates[:top_n])]

    return {
        "query": {
            "country": country_cn, "postcode": postcode, "actual_kg": round(weight_kg, 3),
            "dims_cm": dims, "cargo": cargo_cn, "item_name": item_name, "sort_mode": sort_mode,
        },
        "source_file": rates_db.get("source_file", ""),
        "prohibited_blocks": [],
        "item_warnings": item_warnings,
        "total_eligible_channels": len(candidates),
        "top_routes": results,
        "skipped_count": len(skipped),
    }


def main():
    parser = argparse.ArgumentParser(description="Calculate top N optimal shipping routes.")
    parser.add_argument("--country", required=True, help="Destination country (e.g. US, 美国, DE, 德国, UK)")
    parser.add_argument("--weight", required=True, help="Actual weight (default kg, e.g. 0.8 or 800g)")
    parser.add_argument("--unit", default="kg", choices=["kg", "g", "lb"], help="Weight unit if not suffixed")
    parser.add_argument("--dims", default="", help="Parcel dimensions L*W*H in cm (e.g. 45*12*8)")
    parser.add_argument("--postcode", default="", help="Destination postcode (for remote/unserviced/zone checks)")
    parser.add_argument("--cargo", default="普货", help="Cargo type: 普货/带电/化妆品/服装/特货")
    parser.add_argument("--item", default="", help="Product name or title (for prohibited item screening)")
    parser.add_argument("--top", type=int, default=3, help="Number of routes to return (default 3)")
    parser.add_argument("--sort", default="cheapest", choices=["cheapest", "balanced"])
    parser.add_argument("--include-untracked", action="store_true", help="Include untracked postal lines")
    parser.add_argument("--json", action="store_true", help="Output raw JSON")
    args = parser.parse_args()

    w_kg = parse_weight_kg(args.weight, args.unit)
    dims = parse_dims_cm(args.dims) if args.dims else None
    res = find_routes(
        country=args.country, weight_kg=w_kg, dims=dims, postcode=args.postcode,
        cargo=args.cargo, item_name=args.item, include_untracked=args.include_untracked,
        top_n=args.top, sort_mode=args.sort,
    )

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    q = res["query"]
    print(f"目的地: {q['country']}" + (f" (邮编: {q['postcode']})" if q["postcode"] else "") +
          f" | 实重: {q['actual_kg']} kg | 属性: {q['cargo']}" +
          (f" | 尺寸: {'×'.join(str(x) for x in q['dims_cm'])} cm" if q["dims_cm"] else ""))

    if res.get("prohibited_blocks"):
        print("\n⛔ 【违禁品拦截】检测到禁运/限运物品，禁止直接发货：")
        for b in res["prohibited_blocks"]:
            print(f"  - {b}")
        print("请核实商品成分/属性并咨询货代客服确认是否可走特货或改渠道。")
        return

    if res.get("item_warnings"):
        print("\n⚠️ 【敏感汽配提醒】：")
        for w in res["item_warnings"]:
            print(f"  - {w}")

    print(f"匹配可用渠道: {res['total_eligible_channels']} 条 (报价来源: {res['source_file']})\n")

    if not res["top_routes"]:
        print("未找到满足当前重量/尺寸/邮编条件的可用渠道，请检查输入参数或咨询货代客服。")
        return

    print("| 排名 | 渠道名称 | 代码 | 参考时效 | 计费重(kg) | 基础运费(RMB) | 附加费(RMB) | 总运费(RMB) | 备注 |")
    print("|---|---|---|---|---:|---:|---:|---:|---|")
    for r in res["top_routes"]:
        print(f"| {r['tag']} | {r['channel']} | {r['code']} | {r['transit']} | {r['billable_kg']} | {r['base_cost_rmb']:.2f} | {r['surcharge_rmb']:.2f} | **{r['total_cost_rmb']:.2f}** | {r['notes'] or '-'} |")


if __name__ == "__main__":
    main()
