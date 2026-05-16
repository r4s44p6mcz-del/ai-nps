from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pandas as pd


SOURCE = Path("/Users/yr/ai/nps/NPS—VOC -4月 - PNPS.xlsx")
OUTPUT_DIR = Path("/Users/yr/ai/nps/outputs/nps_neutral_semantics")
JSON_OUT = OUTPUT_DIR / "neutral_semantics_results.json"
CSV_SUMMARY = OUTPUT_DIR / "neutral_semantics_summary.csv"
CSV_DETAIL = OUTPUT_DIR / "neutral_semantics_detail.csv"


PRODUCT_DISSATISFACTION_OPEN_COLS = [
    "您认为“整体造型设计”哪些方面让您不满意？（开放题）",
    "您认为“续航补能”哪些方面让您不满意？",
    "您认为“空间舒适体验”哪些方面让您不满意？",
    "您认为“驾驶体验”哪些方面让您不满意？",
    "您认为“内外饰品质”哪些方面让您不满意？",
    "您认为“智能空间”哪些方面让您不满意？",
    "您认为“辅助驾驶”哪些方面让您不满意？",
    "您认为“健康安全”哪些方面让您不满意？",
]


ITEMS = [
    {
        "group": "总体",
        "item": "整体推荐意愿",
        "score_col": "综合您的整体体验，您有多大可能推荐阿维塔？",
        "open_cols": ["请填写您给出该分数的原因："],
        "open_type": "整体原因开放题",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "销售服务",
        "score_col": "销售服务",
        "open_cols": ["购车环节主观反馈"],
        "open_type": "直接主观反馈",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "交付服务",
        "score_col": "交付服务",
        "open_cols": ["交车环节主观反馈"],
        "open_type": "直接主观反馈",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "售后服务（维保环节，仅进店维保用户）",
        "score_col": "售后服务",
        "open_cols": ["维保环节主观反馈"],
        "open_type": "分支直接主观反馈",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "售后服务（售后环节）",
        "score_col": "售后服务_1",
        "open_cols": ["售后环节主观反馈"],
        "open_type": "直接主观反馈",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "品牌形象",
        "score_col": "品牌形象",
        "open_cols": ["品牌形象主观反馈"],
        "open_type": "直接主观反馈",
        "context": "general",
    },
    {
        "group": "一级体验",
        "item": "产品体验",
        "score_col": "产品体验",
        "open_cols": PRODUCT_DISSATISFACTION_OPEN_COLS,
        "open_type": "8个产品子维度不满意开放题合并（代理）",
        "context": "dissatisfaction_proxy",
    },
    {
        "group": "产品子维度",
        "item": "整体造型设计",
        "score_col": "您对“整体造型设计”是否满意（含外饰、内饰）?",
        "open_cols": ["您认为“整体造型设计”哪些方面让您不满意？（开放题）"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "续航补能",
        "score_col": "您对“续航补能”是否满意？",
        "open_cols": ["您认为“续航补能”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "空间舒适体验",
        "score_col": "您对“空间舒适体验”是否满意？",
        "open_cols": ["您认为“空间舒适体验”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "驾驶体验",
        "score_col": "您对“驾驶体验”是否满意？",
        "open_cols": ["您认为“驾驶体验”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "内外饰品质",
        "score_col": "您对“内外饰品质”是否满意？",
        "open_cols": ["您认为“内外饰品质”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "智能空间",
        "score_col": "您对“智能空间”是否满意？",
        "open_cols": ["您认为“智能空间”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "辅助驾驶",
        "score_col": "您对“辅助驾驶”是否满意？",
        "open_cols": ["您认为“辅助驾驶”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
    {
        "group": "产品子维度",
        "item": "健康安全",
        "score_col": "您对“健康安全”是否满意？",
        "open_cols": ["您认为“健康安全”哪些方面让您不满意？"],
        "open_type": "不满意开放题",
        "context": "dissatisfaction",
    },
]


EMPTY_LIKE_RE = re.compile(
    r"^\s*(其他请备注|无|没有|暂无|没了|没|否|不清楚|不知道|无意见|没意见|"
    r"暂时没有|目前没有|还好|还行|一般|可以|1|0|\.|\?|？|-|—|/|NA|N/A|nan)\s*$",
    re.I,
)

NEGATIVE_PATTERNS = [
    r"不满意|不推荐|不会推荐|不愿意|不想推荐|不值得",
    r"背刺|韭菜|失望|后悔|坑|欺骗|忽悠|套路|糟糕|垃圾|拉胯|太拉",
    r"差|不好|不行|不够|不足|不准|不灵|不稳|不便|不舒服|不合理|不清晰|不透明",
    r"慢|少|短|小|低|弱|贵|乱|复杂|麻烦|难|烦|卡|顿|延迟",
    r"虚标|打折|缩水|掉电|耗电|电耗|充电慢|充电桩少|续航.*低|续航.*短",
    r"异响|噪音|风噪|路噪|胎噪|抖|颠|晃|震|侧倾|发飘|刹车|转弯半径|拐弯半径",
    r"故障|问题|异常|坏|鼓包|瑕疵|漏|无法|不能|没有|不给|未解决|不解决",
    r"担心|悬|倒闭|保值|贬值|换代|升级|权益|承诺.*没|承诺.*未",
    r"偏右|误判|退出|识别|泊车.*不到位|智驾.*差|车机.*卡|语音.*傻",
]

POSITIVE_PATTERNS = [
    r"满意|喜欢|推荐|值得|认可|信任|支持",
    r"好看|漂亮|帅|高级|豪华|档次|科技感|品质好",
    r"不错|很好|挺好|非常好|可以的|优秀|给力|方便|便捷",
    r"舒适|舒服|安静|静音|稳|好开|省电|续航.*好|充电.*快",
    r"服务好|热情|专业|响应快|讲解.*清楚|态度好",
    r"性价比高|配置高|智能|智驾.*好|颜值",
]

NEG_RE = re.compile("|".join(NEGATIVE_PATTERNS), re.I)
POS_RE = re.compile("|".join(POSITIVE_PATTERNS), re.I)


def clean_text(value: object) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    text = text.replace("其他请备注", "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def combine_open_text(row: pd.Series, cols: list[str]) -> str:
    parts = []
    for col in cols:
        if col in row.index:
            text = clean_text(row[col])
            if text:
                parts.append(text)
    return "；".join(parts)


def is_empty_cell(row: pd.Series, cols: list[str]) -> bool:
    for col in cols:
        if col in row.index and pd.notna(row[col]) and str(row[col]).strip() != "":
            return False
    return True


def classify_text(text: str, context: str) -> tuple[str, str]:
    cleaned = clean_text(text)
    if not cleaned or EMPTY_LIKE_RE.match(cleaned):
        return "主观语义中立", "无有效情绪信息或仅为空泛回答"

    neg = bool(NEG_RE.search(cleaned))
    pos = bool(POS_RE.search(cleaned))

    if context in {"dissatisfaction", "dissatisfaction_proxy"}:
        if pos and not neg:
            return "主观语义推荐", "不满意题中出现明确正向表达"
        if neg or len(cleaned) >= 2:
            return "主观语义贬损", "题干为不满意追问，非空有效描述按负向问题处理"
        return "主观语义中立", "描述信息不足"

    if neg:
        return "主观语义贬损", "包含明显不满/风险/否定表达"
    if pos:
        return "主观语义推荐", "包含明显认可/满意/推荐表达"
    return "主观语义中立", "未出现明确正负情绪，偏客观陈述或信息不足"


def pct(numerator: int | float, denominator: int | float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def main() -> None:
    df = pd.read_excel(SOURCE, sheet_name="4月总体", dtype=object)
    details = []
    summaries = []

    for spec in ITEMS:
        score = pd.to_numeric(df[spec["score_col"]], errors="coerce")
        valid_mask = score.notna()
        neutral_mask = valid_mask & score.isin([7, 8])
        n_valid = int(valid_mask.sum())
        n_neutral = int(neutral_mask.sum())
        n_7 = int((score == 7).sum())
        n_8 = int((score == 8).sum())

        neutral_df = df.loc[neutral_mask].copy()
        semantic_counts = {
            "主观语义贬损": 0,
            "主观语义中立": 0,
            "主观语义推荐": 0,
        }
        empty_count = 0
        invalid_like_count = 0

        for idx, row in neutral_df.iterrows():
            raw_empty = is_empty_cell(row, spec["open_cols"])
            text = combine_open_text(row, spec["open_cols"])
            if raw_empty:
                empty_count += 1
                label = "主观题为空"
                reason = "对应主观题为空，未进入语义三分类"
            else:
                label, reason = classify_text(text, spec["context"])
                semantic_counts[label] += 1
                if EMPTY_LIKE_RE.match(clean_text(text)):
                    invalid_like_count += 1

            details.append(
                {
                    "题项组": spec["group"],
                    "评分项": spec["item"],
                    "评分字段": spec["score_col"],
                    "对应主观题": " + ".join(spec["open_cols"]),
                    "主观题口径": spec["open_type"],
                    "样本行号(Excel数据行)": int(idx + 2),
                    "问卷下发ID": row.get("问卷下发ID", ""),
                    "中立评分": int(score.loc[idx]),
                    "主观题是否为空": "是" if raw_empty else "否",
                    "主观回答合并文本": text,
                    "语义分类": label,
                    "分类依据": reason,
                    "车型": row.get("车型", ""),
                    "大区": row.get("大区", ""),
                    "提交时间": row.get("提交时间", ""),
                }
            )

        semantic_total = n_neutral - empty_count
        summaries.append(
            {
                "题项组": spec["group"],
                "评分项": spec["item"],
                "评分字段": spec["score_col"],
                "对应主观题": " + ".join(spec["open_cols"]),
                "主观题口径": spec["open_type"],
                "有效评分样本n": n_valid,
                "中立人数(7-8)": n_neutral,
                "7分人数": n_7,
                "8分人数": n_8,
                "中立占比": pct(n_neutral, n_valid),
                "中立时主观题为空数": empty_count,
                "中立时主观题为空占比": pct(empty_count, n_neutral),
                "语义分析样本数(中立且非空)": semantic_total,
                "主观语义贬损数": semantic_counts["主观语义贬损"],
                "主观语义中立数": semantic_counts["主观语义中立"],
                "主观语义推荐数": semantic_counts["主观语义推荐"],
                "主观语义贬损占非空": pct(semantic_counts["主观语义贬损"], semantic_total),
                "主观语义中立占非空": pct(semantic_counts["主观语义中立"], semantic_total),
                "主观语义推荐占非空": pct(semantic_counts["主观语义推荐"], semantic_total),
                "非空但无有效情绪信息数": invalid_like_count,
                "分析备注": "产品体验无直接开放题，使用8个产品子维度不满意开放题合并作为代理"
                if spec["item"] == "产品体验"
                else "",
            }
        )

    summary_df = pd.DataFrame(summaries)
    detail_df = pd.DataFrame(details)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(CSV_SUMMARY, index=False, encoding="utf-8-sig")
    detail_df.to_csv(CSV_DETAIL, index=False, encoding="utf-8-sig")
    JSON_OUT.write_text(
        json.dumps(
            {
                "source": str(SOURCE),
                "neutral_definition": "NPS口径下7-8分为中立/Passive",
                "semantic_method": "规则词典 + 题干上下文。产品子维度不满意开放题中，非空有效描述默认视为负向问题，除非出现明确正向表达。",
                "summary": summaries,
                "detail": details,
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    show = summary_df[
        [
            "评分项",
            "有效评分样本n",
            "中立人数(7-8)",
            "7分人数",
            "8分人数",
            "中立时主观题为空数",
            "语义分析样本数(中立且非空)",
            "主观语义贬损数",
            "主观语义中立数",
            "主观语义推荐数",
        ]
    ].copy()
    print(show.to_string(index=False))
    print(f"Saved: {CSV_SUMMARY}")
    print(f"Saved: {CSV_DETAIL}")
    print(f"Saved: {JSON_OUT}")


if __name__ == "__main__":
    main()
