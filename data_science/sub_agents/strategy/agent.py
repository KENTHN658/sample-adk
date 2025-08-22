# Copyright 2025 Google LLC
# Licensed under the Apache License, Version 2.0

import os
from google.adk.agents import Agent
from google.adk.agents.callback_context import CallbackContext
from .prompts import return_instructions_strategy
from .tools import (
    discover_views,
    driver_analysis_plan,
    simulate_free_shipping_threshold,
    simulate_bundle_from_pairs,
    simulate_installment_opportunity,
    synthesize_playbook_markdown,
)

def setup_before_agent_call(callback_context: CallbackContext):
    # ไม่มีค่า static ใด ๆ – Strategy agent จะกินสรุป/ผล query จาก state
    pass



strategy_agent = Agent(
    model=os.getenv("STRATEGY_AGENT_MODEL"),
    name="strategy_agent",
    instruction=return_instructions_strategy(),
    tools=[
        discover_views,
        driver_analysis_plan,
        simulate_free_shipping_threshold,
        simulate_bundle_from_pairs,
        simulate_installment_opportunity,
        synthesize_playbook_markdown,
    ],
    before_agent_callback=setup_before_agent_call,
)
