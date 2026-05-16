from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd


SOURCE = Path("/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx")
OUTPUT = Path("/Users/yr/ai/nps/outputs/nps_confidence/nps_confidence_data.json")


Z_95 = 1.96


ITEMS = [
    {
        "column": "综合您的整体体验，您有多大可能推荐阿维塔？",
        "item": "整体推荐意愿",
        "group": "总体NPS",
    },
    {"column": "销售服务", "item": "销售服务", "group": "一级体验"},
    {"column": "交付服务", "item": "交付服务", "group": "一级体验"},
    {
        "column": "售后服务",
        "item": "售后服务（维保环节，仅进店维保用户）",
        "group": "一级体验",
    },
    {
        "column": "售后服务_1",
        "item": "售后服务（售后环节）",
        "group": "一级体验",
    },
    {"column": "品牌形象", "item": "品牌形象", "group": "一级体验"},
    {"column": "产品体验", "item": "产品体验", "group": "一级体验"},
    {
        "column": "您对“整体造型设计”是否满意（含外饰、内饰）?",
        "item": "整体造型设计",
        "group": "产品子维度",
    },
    {
        "column": "您对“续航补能”是否满意？",
        "item": "续航补能",
        "group": "产品子维度",
    },
    {
        "column": "您对“空间舒适体验”是否满意？",
        "item": "空间舒适体验",
        "group": "产品子维度",
    },
    {
        "column": "您对“驾驶体验”是否满意？",
        "item": "驾驶体验",
        "group": "产品子维度",
    },
    {
        "column": "您对“内外饰品质”是否满意？",
        "item": "内外饰品质",
        "group": "产品子维度",
    },
    {
        "column": "您对“智能空间”是否满意？",
        "item": "智能空间",
        "group": "产品子维度",
    },
    {
        "column": "您对“辅助驾驶”是否满意？",
        "item": "辅助驾驶",
        "group": "产品子维度",
    },
    {
        "column": "您对“健康安全”是否满意？",
        "item": "健康安全",
        "group": "产品子维度",
    },
]


def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float | None, float | None]:
    if n <= 0:
        return None, None
    p = k / n
    denom = 1 + z**2 / n
    center = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) / n) + (z**2 / (4 * n**2))) / denom
    return center - half, center + half


def metric_row(df: pd.DataFrame, spec: dict[str, str]) -> tuple[dict, dict]:
    s = pd.to_numeric(df[spec["column"]], errors="coerce").dropna()
    n = int(s.shape[0])
    counts = {score: int((s == score).sum()) for score in range(11)}
    promoter = counts[9] + counts[10]
    detractor = sum(counts[i] for i in range(0, 7))
    passive = counts[7] + counts[8]

    p_promoter = promoter / n if n else np.nan
    p_detractor = detractor / n if n else np.nan
    p_passive = passive / n if n else np.nan
    nps = p_promoter - p_detractor
    se_nps = (
        math.sqrt(
            (
                p_promoter * (1 - p_promoter)
                + p_detractor * (1 - p_detractor)
                + 2 * p_promoter * p_detractor
            )
            / n
        )
        if n
        else np.nan
    )
    moe_nps = Z_95 * se_nps
    nps_low = max(-1, nps - moe_nps)
    nps_high = min(1, nps + moe_nps)

    mean = float(s.mean()) if n else np.nan
    sd = float(s.std(ddof=1)) if n > 1 else np.nan
    # n is at least 140 for included score items, so the normal approximation is
    # effectively identical to a t critical value at one decimal-point precision.
    mean_moe = Z_95 * sd / math.sqrt(n) if n > 1 else np.nan
    mean_low = mean - mean_moe if n > 1 else np.nan
    mean_high = mean + mean_moe if n > 1 else np.nan

    p_low, p_high = wilson_interval(promoter, n)
    d_low, d_high = wilson_interval(detractor, n)
    pa_low, pa_high = wilson_interval(passive, n)

    if n < 200:
        stability = "低：样本量<200，趋势比较需谨慎"
    elif moe_nps * 100 <= 5:
        stability = "高：NPS误差≤±5分"
    elif moe_nps * 100 <= 10:
        stability = "中：NPS误差±5-10分"
    else:
        stability = "低：NPS误差>±10分"

    row = {
        "题项组": spec["group"],
        "题项": spec["item"],
        "原始字段": spec["column"],
        "有效样本n": n,
        "Promoter人数(9-10)": promoter,
        "Passive人数(7-8)": passive,
        "Detractor人数(0-6)": detractor,
        "Promoter占比": p_promoter,
        "Passive占比": p_passive,
        "Detractor占比": p_detractor,
        "Promoter占比95%CI下限": p_low,
        "Promoter占比95%CI上限": p_high,
        "Detractor占比95%CI下限": d_low,
        "Detractor占比95%CI上限": d_high,
        "Passive占比95%CI下限": pa_low,
        "Passive占比95%CI上限": pa_high,
        "NPS": nps * 100,
        "NPS标准误(SE)": se_nps * 100,
        "NPS 95%CI下限": nps_low * 100,
        "NPS 95%CI上限": nps_high * 100,
        "NPS误差范围±": moe_nps * 100,
        "平均分": mean,
        "平均分95%CI下限": mean_low,
        "平均分95%CI上限": mean_high,
        "稳定性判断": stability,
    }
    dist = {"题项组": spec["group"], "题项": spec["item"], **{str(i): counts[i] for i in range(11)}}
    return row, dist


def main() -> None:
    df = pd.read_excel(SOURCE, sheet_name="4月总体", dtype=object)
    rows = []
    dists = []
    missing = []
    for item in ITEMS:
        if item["column"] not in df.columns:
            missing.append(item["column"])
            continue
        row, dist = metric_row(df, item)
        rows.append(row)
        dists.append(dist)

    if missing:
        raise ValueError(f"Missing expected columns: {missing}")

    summary_df = pd.DataFrame(rows)
    dist_df = pd.DataFrame(dists)
    overall = summary_df.loc[summary_df["题项"] == "整体推荐意愿"].iloc[0].to_dict()
    weakest = summary_df.sort_values("NPS").head(5)[
        ["题项组", "题项", "有效样本n", "NPS", "NPS 95%CI下限", "NPS 95%CI上限", "NPS误差范围±"]
    ].to_dict(orient="records")
    strongest = summary_df.sort_values("NPS", ascending=False).head(5)[
        ["题项组", "题项", "有效样本n", "NPS", "NPS 95%CI下限", "NPS 95%CI上限", "NPS误差范围±"]
    ].to_dict(orient="records")

    payload = {
        "source": str(SOURCE),
        "sheet": "4月总体",
        "respondents": int(df.shape[0]),
        "confidence_level": "95%",
        "z": Z_95,
        "generated_note": "NPS按 Promoter(9-10)-Detractor(0-6) 计算；置信区间使用多项分布差值标准误，比例CI使用Wilson方法。",
        "metrics": rows,
        "distribution": dist_df.to_dict(orient="records"),
        "overall": overall,
        "weakest": weakest,
        "strongest": strongest,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(OUTPUT)
    print(summary_df[["题项", "有效样本n", "NPS", "NPS 95%CI下限", "NPS 95%CI上限", "NPS误差范围±", "稳定性判断"]].to_string(index=False))


if __name__ == "__main__":
    main()
