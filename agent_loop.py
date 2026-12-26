# -*- coding: utf-8 -*-
"""
设备控制 Agent：最小循环（Day 3）
================================================

【学什么】
Agent 的本质是一个「循环」，而不是一次函数调用：

    感知输入 → LLM 决策（要不要调工具）→ 执行工具 → 把结果喂回 LLM → 再决策 → …… → 输出最终答案

本示例用规则实现的 MockLLM 代替真实大模型，让你不依赖任何 API Key
就能看清这个循环的每一步：什么时候决定调工具、什么时候决定收工。
理解了它，你就理解了所有 Agent 框架（LangChain、AutoGen、OpenAI
Function Calling）的共同骨架。

【怎么跑】
    python agent_loop.py

【预期输出】
    依次打印循环的每一轮：LLM 的决策（工具调用 or 最终回答）、
    工具执行结果，以及最后一轮的自然语言回答。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable
from prompts import SYSTEM_PROMPT


# ----------------------------------------------------------------------
# 1. 工具定义：Agent 的「手」
# ----------------------------------------------------------------------
def calculator(expression: str) -> str:
    """计算一个只含数字与 + - * / ( ) 的算术表达式。"""
    allowed = set("0123456789+-*/.() ")
    if not set(expression) <= allowed:
        return f"错误：表达式含有非法字符 -> {expression!r}"
    try:
        return str(eval(expression, {"__builtins__": {}}, {}))  # noqa: S307
    except Exception as exc:  # 出错不可怕，返回错误信息让 LLM 自我修正
        return f"计算出错：{exc}"




LIGHTS = {"客厅": False}   # ← 我加的①：记住每盏灯开没开


def toggle_light(room: str) -> str:
    """打开 / 关闭某个房间的灯（mock：只返回一句模拟话，不接真设备）。"""
    LIGHTS[room] = not LIGHTS[room]   # ← 我加的②：翻转，开变关、关变开
    return f"{room}灯已经{'开了' if LIGHTS[room] else '关了'}（模拟）"   # ← 我加的③：按状态说话


def set_brightness(room: str, level: int) -> str:
    """把某个房间的灯调到指定亮度（mock）。"""
    return f"{room}灯亮度已调到 {level}%（mock）"

def set_color(room: str, color: str) -> str:
    """把某个房间的灯换成指定颜色（mock）。"""
    return f"{room}灯颜色已调成 {color}（mock）"

def get_current_time() -> str:
    print(">>> get_current_time 被调用了")
    return "2026-12-21 23:40"

def read_device(device_id: str) -> str:
    with open('devices.json', encoding='utf-8') as f:
        d = json.load(f)
    if device_id not in d:
        return "没有这台设备：" + device_id
    dev = d[device_id]
    if dev["temperature"] is None:          # ← 补2：读数为空（如传送带离线）
        return f"{device_id}：离线，读数缺失"
    return f"{device_id}：温度 {dev['temperature']}℃，振动 {dev['vib_rms_x']} mm/s"


TOOLS: dict[str, Callable[..., str]] = {
    "calculator": calculator,
    "toggle_light": toggle_light,
    "set_brightness": set_brightness,
    "set_color": set_color,
    "get_current_time": get_current_time,
    "read_device": read_device
}


# ----------------------------------------------------------------------
# 2. Mock LLM：用规则模拟「决策」
# ----------------------------------------------------------------------
@dataclass
class LLMResponse:
    """LLM 的两种输出：要么发起工具调用，要么给出最终回答。"""

    final_answer: str | None = None
    tool_call: dict | None = None  # {"name": ..., "arguments": {...}}


class MockLLM:
    """极简规则版 LLM：演示循环机制，不关心智能程度。

    真实场景下，这里是一次 HTTP 请求，模型基于全部历史消息决定
    下一步动作。我们用几条 if 规则模拟同样的「决策接口」。
    """

    def __init__(self, user_input: str):
        self.user_input = user_input
        self.step = 0

    def respond(self, messages: list[dict]) -> LLMResponse:
        self.step += 1
        # 第 1 步：看到用户输入，决定调哪个工具
        if self.step == 1:
            if "调到" in self.user_input or "亮度" in self.user_input:
                nums = re.findall(r"\d+", self.user_input)
                level = int(nums[0]) if nums else 50
                return LLMResponse(
                    tool_call={
                        "name": "set_brightness",
                        "arguments": {"room": "客厅", "level": level},
                    }
                )
            
            if "颜色" in self.user_input or "换成" in self.user_input:
                return LLMResponse(
                tool_call={"name": "set_color", "arguments": {"room": "客厅", "color": "红色"}}
            )

            if "时间" in self.user_input or "几点" in self.user_input:
                return LLMResponse(
                    tool_call={"name": "get_current_time", "arguments": {}}
                )

            if "状态" in self.user_input or "设备" in self.user_input:   # ← 补1：让模型认得"设备/状态"
                name = "空压机-01"
                if "传送带" in self.user_input:
                    name = "传送带-01"
                elif "数控" in self.user_input:
                    name = "数控机床-01"
                return LLMResponse(
                    tool_call={"name": "read_device", "arguments": {"device_id": name}}
                )


            if "灯" in self.user_input:
                return LLMResponse(
                    tool_call={"name": "toggle_light", "arguments": {"room": "客厅"}}
                )
            return LLMResponse(
                tool_call={
                    "name": "calculator",
                    "arguments": {"expression": "(3 + 5) * 12"},
                }
            )
        # 第 2 步：工具结果已回到 messages，给出最终回答
        tool_result = messages[-1]["content"]
        return LLMResponse(final_answer=f"根据工具结果：{tool_result}")


# ----------------------------------------------------------------------
# 3. Agent 主循环：本示例的核心
# ----------------------------------------------------------------------
@dataclass
class AgentState:
    messages: list[dict] = field(default_factory=list)
    max_steps: int = 5  # 必须设上限，防止 LLM 永远不收敛导致死循环


def run_agent(user_input: str) -> str:
    """Agent 循环的最小实现，所有框架的骨架都长这样。"""
    llm = MockLLM(user_input)

    state = AgentState(messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ])

    for step in range(1, state.max_steps + 1):
        print(f"\n--- 第 {step} 轮 ---")
        print("  [messages]")
        for m in state.messages:
            text = m["content"].replace("\n", " ")[:45]
            print(f"    [{m['role']}] {text}")

        response = llm.respond(state.messages)
        if response.final_answer is not None:
            # 分支 A：LLM 认为信息足够，结束循环
            print(f"[最终回答] {response.final_answer}")
            return response.final_answer

        # 分支 B：LLM 要求调用工具
        call = response.tool_call
        print(f"[LLM 决策] 调用工具 {call['name']}，参数 {json.dumps(call['arguments'], ensure_ascii=False)}")
        tool_fn = TOOLS.get(call["name"])
        result = tool_fn(**call["arguments"]) if tool_fn else "错误：工具不存在"
        print(f"[工具结果] {result}")

        # 关键一步：把工具结果追加到消息历史，作为下一轮 LLM 决策的输入
        state.messages.append({"role": "assistant", "content": json.dumps(call, ensure_ascii=False)})
        state.messages.append({"role": "tool", "content": result})

    return "达到最大步数，强制终止。"


if __name__ == "__main__":
    #print("===== 用例 1：开灯 =====")
    #run_agent("打开客厅的灯")
    #run_agent("打开客厅的灯")   # ← 我加的④：同一进程连开两次，看状态会不会变

    print("\n===== 用例 6：空压机（在线，有读数）=====")
    run_agent("空压机-01 现在什么状态")

    print("\n===== 用例 7：数控机床（在线，有读数）=====")
    run_agent("数控机床-01 现在什么状态")

    print("\n===== 用例 8：传送带（离线，读数为空）=====")
    run_agent("传送带-01 现在什么状态")


    # 用例 2~5 先注释掉，只看用例 1（想恢复就删掉行首的 #）
    # print("\n===== 用例 2：调亮度 =====")
    # run_agent("把客厅灯调到 50%")
    # print("\n===== 用例 3：算术（旧用例，确认没被改坏）=====")
    # run_agent("帮我算一下 (3 + 5) * 12 等于多少")
    #
    # print("\n===== 用例 4：换颜色 =====")
    # run_agent("把客厅灯换成红色")
    #
    # print("\n===== 用例 5：问时间 =====")
    # run_agent("现在几点了")


