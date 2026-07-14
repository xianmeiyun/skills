#!/usr/bin/env python3
"""Validate the completeness of a product-project-plan intake JSON file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


CHECKS = {
    "P0": {
        "project.product_name": "产品名称",
        "project.market": "目标市场/地区",
        "project.primary_objective": "首要项目目标",
        "product.category": "产品类别",
        "product.approved_uses": "批准/适用用途",
    },
    "P1": {
        "project.planning_period": "规划周期",
        "project.success_metrics": "成功指标",
        "product.features_or_ingredients": "核心特征/成分/技术",
        "audience_and_market.known_audiences": "已知目标人群",
        "audience_and_market.competitors": "关键竞品",
        "commercial.channels": "计划渠道",
        "organization.project_owner": "项目负责人",
    },
    "P2": {
        "project.budget_cap": "预算上限",
        "commercial.expected_net_price": "预期净成交价",
        "commercial.unit_variable_cost": "单位变动成本",
        "commercial.platform_fee_rate": "平台费率",
        "commercial.fulfillment_cost_per_order": "单笔履约成本",
        "commercial.expected_refund_rate": "预期退款率",
        "commercial.historical_funnel_metrics": "历史漏斗指标",
        "commercial.inventory_or_capacity": "库存或产能",
        "organization.compliance_owner": "合规审查人",
    },
}


def get_path(data: dict[str, Any], dotted_path: str) -> Any:
    value: Any = data
    for part in dotted_path.split("."):
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def is_missing(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def validate(data: dict[str, Any]) -> dict[str, Any]:
    missing: dict[str, list[dict[str, str]]] = {priority: [] for priority in CHECKS}
    for priority, fields in CHECKS.items():
        for path, label in fields.items():
            if is_missing(get_path(data, path)):
                missing[priority].append({"path": path, "label": label})

    objective = str(get_path(data, "project.primary_objective") or "").lower()
    sales_terms = ("销售", "营收", "gmv", "revenue", "sales")
    if any(term in objective for term in sales_terms) and is_missing(
        get_path(data, "commercial.sales_target")
    ):
        missing["P1"].append(
            {"path": "commercial.sales_target", "label": "销售/营收目标值"}
        )

    if missing["P0"]:
        mode = "框架模式"
    elif missing["P1"] or len(missing["P2"]) >= 3:
        mode = "假设版"
    else:
        mode = "决策版"

    questions = [item["label"] for item in missing["P0"] + missing["P1"]][:3]
    return {
        "recommended_mode": mode,
        "missing": missing,
        "priority_questions": questions,
        "note": "本结果仅检查字段完整度，不核验事实、来源或合规性。",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intake", type=Path, help="Path to an intake JSON file")
    args = parser.parse_args()

    try:
        data = json.loads(args.intake.read_text(encoding="utf-8"))
    except FileNotFoundError:
        parser.error(f"file not found: {args.intake}")
    except json.JSONDecodeError as error:
        parser.error(f"invalid JSON: {error}")

    if not isinstance(data, dict):
        parser.error("top-level JSON value must be an object")

    print(json.dumps(validate(data), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
