# device-agent-dashboard

设备控制 Agent —— 从最小循环开始，逐步做成能演示的看板。

当前进度：**Day 3**（第 1 周）。全部是 mock，不接真实设备，不花钱调 API。

## 怎么跑

```
python agent_loop.py
```

## 现在能做什么

| 指令示例 | 会调用的工具 | 输出 |
|---|---|---|
| 打开客厅的灯 | `toggle_light` | 客厅灯已打开（mock） |
| 把客厅灯调到 50% | `set_brightness` | 客厅灯亮度已调到 50%（mock） |
| 帮我算一下 (3 + 5) * 12 等于多少 | `calculator` | 96 |

## 结构

- `agent_loop.py`
  - 工具定义：`calculator` / `toggle_light` / `set_brightness`，都返回字符串
  - `TOOLS`：工具名 → 函数，主循环靠名字查表
  - `MockLLM`：用几条 if 规则模拟「决策」，返回 `tool_call` 或 `final_answer`
  - `run_agent`：最小 Agent 循环（决策 → 执行 → 回填 → 再决策），`max_steps = 5`

## 已知限制（故意留着的，后面几周解决）

1. 房间名写死成「客厅」：说「卧室」也会去动客厅。
2. 亮度从文本里抓第一个数字，抓不到就默认 50，没做 0–100 校验。
3. `MockLLM` 只认关键词，不是真模型，工具表里有它不认识的名字也不会调用。
4. 步数上限触发时只 `return` 不打印，屏幕上看不到。
- 2026-12-21：学会了 add / commit / push
