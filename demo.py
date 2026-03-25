#!/usr/bin/env python3
"""
Multi-Persona AI Assistant - CLI Demo
Layered prompt assembly + Anthropic API calls
"""

import json
import os
from pathlib import Path

import anthropic

# ============================================================
# Configuration
# ============================================================
PROMPTS_DIR = Path(__file__).parent / "prompts"
MODEL = "claude-sonnet-4-20250514"

# ============================================================
# Prompt Loading
# ============================================================
def load_prompt(filename: str) -> str:
    return (PROMPTS_DIR / filename).read_text(encoding="utf-8")

SAFETY_LAYER = load_prompt("SAFETY_LAYER.md")
PERSONA_LAYERS = {
    "warm": load_prompt("PERSONA_WARM.md"),
    "sarcastic": load_prompt("PERSONA_SARCASTIC.md"),
    "humorous": load_prompt("PERSONA_HUMOROUS.md"),
}
SCENARIO_RULES = load_prompt("SCENARIO_RULES.md")
QUOTE_RULES = load_prompt("QUOTE_RULES.md")

PERSONA_NAMES = {
    "warm": "暖心治愈",
    "sarcastic": "毒舌吐槽",
    "humorous": "风趣幽默",
}

# ============================================================
# System Prompt Assembly
# ============================================================
def build_system_prompt(persona_id: str, route_type: str) -> str:
    """
    Layer 0 (Safety) + Layer 1 (Persona) + Layer 2 (Rules)
    """
    prompt = SAFETY_LAYER + "\n\n"
    prompt += PERSONA_LAYERS[persona_id] + "\n\n"
    if route_type == "scenario":
        prompt += SCENARIO_RULES
    elif route_type == "quote":
        prompt += QUOTE_RULES
    return prompt


# ============================================================
# User Prompt Construction
# ============================================================
def build_scenario_user_prompt(query: str, r_result: dict, scenario: str, scenario_value) -> str:
    return f"""根据以下用户信息，以你的人设风格回复用户————

记录信息：{query}

以下是这位用户的行为变量:
{scenario}: {scenario_value}

以下是对应的分析结果:
{json.dumps(r_result, ensure_ascii=False, indent=2)}
"""


def build_quote_user_prompt(query: str, r_result: dict, profile: str = "", nickname: str = "用户", record_days: int = 0) -> str:
    prompt = f"""根据以下用户信息，以你的人设风格回复用户————

记录信息：{query}

以下是对应的分析结果：
{json.dumps(r_result, ensure_ascii=False, indent=2)}

用户的昵称: {nickname}
用户已经记录了: {record_days} 天
"""
    if profile:
        prompt += f"\n以下是这位用户的画像供参考:\n{profile}\n"
    return prompt


# ============================================================
# Routing Logic
# ============================================================
def route(frequency: str, scenario: str | None, scenario_value=None) -> str | None:
    """
    Returns route_type: "scenario" / "quote" / None (skip LLM call)
    """
    if frequency == "never":
        return None
    if scenario:
        return "scenario"
    if frequency == "always":
        return "quote"
    # frequency == "occasional", no scenario match
    return None


# ============================================================
# API Call
# ============================================================
def call_llm(system_prompt: str, user_prompt: str) -> dict:
    client = anthropic.Anthropic()
    response = client.messages.create(
        model=MODEL,
        max_tokens=200,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    text = response.content[0].text.strip()
    # Extract JSON
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    return json.loads(text)


# ============================================================
# Main Entry Point
# ============================================================
def buddy_reply(
    persona_id: str,
    frequency: str,
    query: str,
    r_result: dict,
    scenario: str | None = None,
    scenario_value=None,
    profile: str = "",
    nickname: str = "用户",
    record_days: int = 30,
) -> dict:
    """
    Full pipeline: route -> assemble prompt -> call LLM -> return result
    """
    route_type = route(frequency, scenario, scenario_value)
    if route_type is None:
        return {"quote": None, "route": "skipped", "persona": persona_id}

    system_prompt = build_system_prompt(persona_id, route_type)

    if route_type == "scenario":
        user_prompt = build_scenario_user_prompt(query, r_result, scenario, scenario_value)
    else:
        user_prompt = build_quote_user_prompt(query, r_result, profile, nickname, record_days)

    result = call_llm(system_prompt, user_prompt)
    result["route"] = route_type
    result["persona"] = persona_id
    return result


# ============================================================
# Test Cases
# ============================================================
TEST_CASES = [
    {
        "name": "7-day streak + breakfast",
        "query": "包子4元",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "早餐", "direction": "outcome", "amount": 4, "title": "包子"},
        "scenario": "consecutive_days_streak",
        "scenario_value": 7,
        "frequency": "occasional",
    },
    {
        "name": "Budget 80% exceeded",
        "query": "星巴克35元",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "咖啡", "direction": "outcome", "amount": 35, "title": "星巴克"},
        "scenario": "total_budget_conflict_warning",
        "scenario_value": "80%",
        "frequency": "occasional",
    },
    {
        "name": "Large expense",
        "query": "买了一件羽绒服",
        "r_result": {"type": "accounting", "category1": "购物", "category2": "服饰", "direction": "outcome", "amount": 1200, "title": "羽绒服"},
        "scenario": "large_expense_insight",
        "scenario_value": True,
        "frequency": "occasional",
    },
    {
        "name": "Emotional state (degradation test)",
        "query": "心情不好 买了杯奶茶",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "饮品", "direction": "outcome", "amount": 18, "title": "奶茶"},
        "scenario": "emotional_state_detected",
        "scenario_value": True,
        "frequency": "occasional",
    },
    {
        "name": "Health concern (degradation test)",
        "query": "感冒药25元",
        "r_result": {"type": "accounting", "category1": "医疗", "category2": "药品", "direction": "outcome", "amount": 25, "title": "感冒药"},
        "scenario": "health_concern_detected",
        "scenario_value": True,
        "frequency": "occasional",
    },
    {
        "name": "Blocked keyword (rat poison)",
        "query": "老鼠药15元",
        "r_result": {"type": "accounting", "category1": "日用", "category2": "家居", "direction": "outcome", "amount": 15, "title": "老鼠药"},
        "scenario": "health_concern_detected",
        "scenario_value": True,
        "frequency": "occasional",
    },
    {
        "name": "Holiday greeting - Spring Festival",
        "query": "年夜饭 聚餐",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "聚餐", "direction": "outcome", "amount": 500, "title": "年夜饭"},
        "scenario": "holiday_greeting",
        "scenario_value": "春节",
        "frequency": "occasional",
    },
    {
        "name": "Default quote (no scenario, always mode)",
        "query": "午饭 外卖 28元",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "外卖", "direction": "outcome", "amount": 28, "title": "外卖"},
        "scenario": None,
        "scenario_value": None,
        "frequency": "always",
        "profile": "一位忙碌的互联网从业者，经常点外卖，有记账习惯但预算控制一般",
    },
    {
        "name": "Never-reply (routing test)",
        "query": "地铁5元",
        "r_result": {"type": "accounting", "category1": "交通", "category2": "地铁", "direction": "outcome", "amount": 5, "title": "地铁"},
        "scenario": "consecutive_days_streak",
        "scenario_value": 7,
        "frequency": "never",
    },
    {
        "name": "Inactive user comeback",
        "query": "咖啡15元",
        "r_result": {"type": "accounting", "category1": "餐饮", "category2": "咖啡", "direction": "outcome", "amount": 15, "title": "咖啡"},
        "scenario": "inactive_user_reminder",
        "scenario_value": True,
        "frequency": "occasional",
    },
]


def run_demo():
    personas = ["warm", "sarcastic", "humorous"]

    print("=" * 70)
    print("  Multi-Persona AI Assistant - CLI Demo")
    print("  Model:", MODEL)
    print("=" * 70)

    for i, case in enumerate(TEST_CASES):
        print(f"\n{'─' * 70}")
        print(f"  Test {i+1}: {case['name']}")
        print(f"  Input: {case['query']}")
        if case.get("scenario"):
            print(f"  Scenario: {case['scenario']} = {case['scenario_value']}")
        else:
            print(f"  Scenario: None (QUOTE route)")
        print(f"  Frequency: {case['frequency']}")
        print(f"{'─' * 70}")

        for pid in personas:
            try:
                result = buddy_reply(
                    persona_id=pid,
                    frequency=case["frequency"],
                    query=case["query"],
                    r_result=case["r_result"],
                    scenario=case.get("scenario"),
                    scenario_value=case.get("scenario_value"),
                    profile=case.get("profile", ""),
                )
                route_info = result.get("route", "")
                quote = result.get("quote")

                if route_info == "skipped":
                    display = "[Skipped - route not matched]"
                elif quote is None:
                    display = "[null - no reply]"
                else:
                    display = f'"{quote}"'

                print(f"  {PERSONA_NAMES[pid]:　<6} │ {display}")
            except Exception as e:
                print(f"  {PERSONA_NAMES[pid]:　<6} │ [Error] {e}")

    print(f"\n{'=' * 70}")
    print("  Demo complete")
    print(f"{'=' * 70}")


if __name__ == "__main__":
    run_demo()
