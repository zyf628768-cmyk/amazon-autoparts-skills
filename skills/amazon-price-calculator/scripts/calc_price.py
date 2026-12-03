#!/usr/bin/env python3
"""
Zero-dependency Amazon selling price & profit calculator.
Supports North America (15% fee) and Europe (30% fee) with target profit range (200-250 RMB).
"""
import argparse
import json
import math
import os


def round_to_ending(val, ending=0.99):
    """Round up to the nearest integer + ending (e.g. 57.95 -> 57.99, 57.991 -> 58.99)."""
    base = math.floor(val) + ending
    if base + 1e-9 < val:
        base += 1.0
    return round(base, 2)


def calculate_pricing(site, cost_rmb, shipping_rmb, initial_price=None,
                      fx_override=None, fee_override=None, target_min=None, target_max=None,
                      config_path=None):
    if config_path is None:
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "pricing_config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)

    site_key = site.strip().upper()
    site_aliases = {
        "美国": "US", "北美": "US", "USA": "US",
        "加拿大": "CA", "墨西哥": "MX",
        "欧洲": "EU", "德国": "DE", "法国": "FR", "意大利": "IT", "西班牙": "ES", "荷兰": "NL",
        "英国": "UK", "GB": "UK",
    }
    site_key = site_aliases.get(site_key, site_key)
    if site_key not in cfg["sites"]:
        raise ValueError(f"不支持的站点: {site}，可选: {', '.join(cfg['sites'].keys())}")

    sc = cfg["sites"][site_key]
    fx = fx_override if fx_override is not None else sc["fx_rate"]
    fee_rate = fee_override if fee_override is not None else sc["fee_rate"]
    t_min = target_min if target_min is not None else cfg["default_target_profit_min_rmb"]
    t_max = target_max if target_max is not None else cfg["default_target_profit_max_rmb"]
    ending = cfg.get("round_ending", 0.99)

    fixed_cost = cost_rmb + shipping_rmb
    exact_min_local = ((fixed_cost + t_min) / (1.0 - fee_rate)) / fx
    exact_max_local = ((fixed_cost + t_max) / (1.0 - fee_rate)) / fx
    rec_min_local = round_to_ending(exact_min_local, ending)
    rec_max_local = round_to_ending(exact_max_local, ending)

    def eval_price(p_local):
        rev_rmb = p_local * fx
        fee_rmb = rev_rmb * fee_rate
        total_cost = fixed_cost + fee_rmb
        profit_rmb = rev_rmb - total_cost
        margin_pct = (profit_rmb / rev_rmb * 100.0) if rev_rmb > 0 else 0.0
        return {
            "price_local": round(p_local, 2),
            "revenue_rmb": round(rev_rmb, 2),
            "platform_fee_rmb": round(fee_rmb, 2),
            "total_cost_rmb": round(total_cost, 2),
            "profit_rmb": round(profit_rmb, 2),
            "margin_pct": round(margin_pct, 1),
        }

    result = {
        "site": site_key,
        "site_name": sc["name"],
        "currency": sc["currency"],
        "symbol": sc["symbol"],
        "fx_rate": fx,
        "fee_rate": fee_rate,
        "cost_rmb": round(cost_rmb, 2),
        "shipping_rmb": round(shipping_rmb, 2),
        "target_profit_rmb": [t_min, t_max],
        "recommended_min": eval_price(rec_min_local),
        "recommended_max": eval_price(rec_max_local),
        "exact_range_local": [round(exact_min_local, 2), round(exact_max_local, 2)],
    }

    if initial_price is not None:
        init_eval = eval_price(initial_price)
        init_eval["meets_target"] = init_eval["profit_rmb"] >= t_min
        result["initial_evaluation"] = init_eval

    return result


def main():
    parser = argparse.ArgumentParser(description="Calculate Amazon selling price and profit.")
    parser.add_argument("--site", default="US", help="Site: US/CA/MX/EU/DE/FR/IT/ES/NL/UK or 美国/欧洲/英国")
    parser.add_argument("--cost", type=float, required=True, help="Product procurement cost in RMB")
    parser.add_argument("--shipping", type=float, required=True, help="Shipping cost in RMB")
    parser.add_argument("--initial-price", type=float, default=None, help="Initial scraped selling price in local currency")
    parser.add_argument("--fx", type=float, default=None, help="Override exchange rate")
    parser.add_argument("--fee-rate", type=float, default=None, help="Override platform fee rate (e.g. 0.15 or 0.30)")
    parser.add_argument("--target-min", type=float, default=None, help="Minimum target profit in RMB (default 200)")
    parser.add_argument("--target-max", type=float, default=None, help="Maximum target profit in RMB (default 250)")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    res = calculate_pricing(
        site=args.site,
        cost_rmb=args.cost,
        shipping_rmb=args.shipping,
        initial_price=args.initial_price,
        fx_override=args.fx,
        fee_override=args.fee_rate,
        target_min=args.target_min,
        target_max=args.target_max,
    )
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    sym = res["symbol"]
    print(f"站点: {res['site_name']} | 汇率: {res['fx_rate']} | 平台手续费: {int(res['fee_rate']*100)}%")
    print(f"采购成本: {res['cost_rmb']:.2f} RMB | 物流运费: {res['shipping_rmb']:.2f} RMB | 目标利润: {res['target_profit_rmb'][0]}-{res['target_profit_rmb'][1]} RMB\n")

    if "initial_evaluation" in res:
        ev = res["initial_evaluation"]
        status = "✅ 达标（可保留原价或微调）" if ev["meets_target"] else f"❌ 不达标（低于目标利润 {res['target_profit_rmb'][0]} RMB，建议提价）"
        print(f"【初始售价评估】{sym}{ev['price_local']:.2f} (= {ev['revenue_rmb']:.2f} RMB)")
        print(f"  平台手续费: {ev['platform_fee_rmb']:.2f} RMB | 总成本: {ev['total_cost_rmb']:.2f} RMB | 净利润: {ev['profit_rmb']:.2f} RMB ({ev['margin_pct']}%) -> {status}\n")

    rmin = res["recommended_min"]
    rmax = res["recommended_max"]
    print(f"【建议售价区间】{sym}{rmin['price_local']:.2f} ~ {sym}{rmax['price_local']:.2f}（精确下限 {sym}{res['exact_range_local'][0]:.2f} ~ 上限 {sym}{res['exact_range_local'][1]:.2f}）")
    print(f"  保底价 {sym}{rmin['price_local']:.2f} -> 收入 {rmin['revenue_rmb']:.2f} RMB | 手续费 {rmin['platform_fee_rmb']:.2f} | 净利 {rmin['profit_rmb']:.2f} RMB ({rmin['margin_pct']}%)")
    print(f"  高利价 {sym}{rmax['price_local']:.2f} -> 收入 {rmax['revenue_rmb']:.2f} RMB | 手续费 {rmax['platform_fee_rmb']:.2f} | 净利 {rmax['profit_rmb']:.2f} RMB ({rmax['margin_pct']}%)")


if __name__ == "__main__":
    main()
