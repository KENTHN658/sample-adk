# Copyright 2025 Google LLC
# Licensed under the Apache License, Version 2.0
import json
from google.adk.tools import ToolContext
from google.adk.tools.agent_tool import AgentTool
from data_science.sub_agents.bigquery.agent import database_agent as _db
from data_science.sub_agents.analytics.agent import root_agent as _ds

async def _call_db(tool_context: ToolContext, request: str):
    tool = AgentTool(agent=_db)
    return await tool.run_async(args={"request": request}, tool_context=tool_context)

async def _call_ds(tool_context: ToolContext, request: str):
    tool = AgentTool(agent=_ds)
    return await tool.run_async(args={"request": request}, tool_context=tool_context)

async def discover_views(request: str, tool_context: ToolContext):
    q = """
List datasets and up to 10 objects per dataset that contain columns related to:
order (id/date/total/price/freight), customer (id/unique), product (id/category),
payment (type/installments/value), delivery (delivered/estimated/lead_time/late),
review (review_score). Return a compact table: dataset, object_name, type, matched_columns.
"""
    out = await _call_db(tool_context, q)
    tool_context.state["strategy_discovery"] = out
    return out

async def driver_analysis_plan(request: str, tool_context: ToolContext):
    disc = tool_context.state.get("strategy_discovery", "")
    prompt = f"""
Discovery:
{disc}

Build a minimal fetch plan (no hardcoded names) for driver analysis:
need fields among: order_date, items_value (or price sum), freight_value,
payment type/installments, delivery days/late flag, review_score, customer id.
If missing, create **Permission Request** with a VIEW template using {{DATASET}} placeholder.
Return the plan and the NL-to-SQL ask.
"""
    out = await _call_ds(tool_context, prompt)
    tool_context.state["strategy_driver_plan"] = out
    return out

async def simulate_free_shipping_threshold(request: str, tool_context: ToolContext):
    plan = tool_context.state.get("strategy_driver_plan", "")
    fetch_q = f"""
Using the plan below, write SQL to fetch last 12 months with:
order_value_ex_freight, freight_value, order_date.
Plan:
{plan}
"""
    await _call_db(tool_context, fetch_q)

    ds_q = """
From rows (order_value_ex_freight, freight_value), scan thresholds P60..P90.
Estimate near-threshold take-rate (+/-10%), added basket to cross threshold,
and expected freight subsidy. Output ranked candidates with net uplift proxy.
"""
    out = await _call_ds(tool_context, ds_q)
    tool_context.state["fs_threshold_sim"] = out
    return out

async def simulate_bundle_from_pairs(request: str, tool_context: ToolContext):
    fetch_q = """
Discover objects that allow co-purchase pairs (or derive from order_id+category).
If not present, **Permission Request** to create {DATASET}.vw_category_pairs_like.
Otherwise fetch top 200 pairs with support/confidence/lift.
"""
    await _call_db(tool_context, fetch_q)

    ds_q = """
Given pairs (cat_a, cat_b, support, lift), simulate:
(A) 5% bundle discount, (B) free shipping on bundle.
Estimate attach-rate uplift and ΔAOV (conservative). Return top 10.
"""
    out = await _call_ds(tool_context, ds_q)
    tool_context.state["bundle_sim"] = out
    return out

async def simulate_installment_opportunity(request: str, tool_context: ToolContext):
    fetch_q = """
Find monthly payment mix (payment_type/installments) with monthly revenue/AOV by category.
If absent, **Permission Request** to create {DATASET}.vw_payment_mix_like and {DATASET}.vw_category_kpis_like.
"""
    await _call_db(tool_context, fetch_q)

    ds_q = """
Detect categories where installment share correlates with higher AOV.
Recommend targeted installment promos and expected ΔAOV with watch-outs.
"""
    out = await _call_ds(tool_context, ds_q)
    tool_context.state["installment_sim"] = out
    return out

async def synthesize_playbook_markdown(request: str, tool_context: ToolContext):
    parts = {
        "discovery": tool_context.state.get("strategy_discovery", ""),
        "plan": tool_context.state.get("strategy_driver_plan", ""),
        "fs": tool_context.state.get("fs_threshold_sim", ""),
        "bundle": tool_context.state.get("bundle_sim", ""),
        "inst": tool_context.state.get("installment_sim", ""),
    }
    prompt = f"""
Compose a Markdown Strategy Playbook:
- Executive summary
- Tactic A: Free‑shipping threshold (use fs)
- Tactic B: High‑lift bundles (use bundle)
- Tactic C: Targeted installments (use inst)
- Target segments, guardrails, KPIs & A/B design
- Data Appendix (discovery + plan)
- Include any **Permission Requests** + DDL templates using {{DATASET}} only.

Inputs:
{json.dumps(parts)[:90000]}
"""
    out = await _call_ds(tool_context, prompt)
    tool_context.state["strategy_playbook"] = out
    return out
