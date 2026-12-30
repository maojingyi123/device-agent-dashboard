import json


# ----------------------------------------------------------------------
# 工具函数（原本住在 agent_loop.py，Day 8 搬到这里）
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

def read_device(device_id : str) -> str:
    with open('devices.json', encoding='utf-8') as f:
        d = json.load(f)
    if device_id not in d:
        return {
        "ok": False,
        "error_code": "unknown_device",
        "message": f"未知设备：{device_id}",
        "available_devices": list(d.keys()),
    }

    dev = d[device_id]
    if dev["temperature"] is None:
        return f"{device_id}：离线，读数缺失"
    return f"{device_id}：温度 {dev['temperature']}℃，振动 {dev['vib_rms_x']} mm/s"


# ----------------------------------------------------------------------
# 工具登记表：工具名 → 说明 + 参数结构 + 函数本体
# ----------------------------------------------------------------------
TOOLS = {
    "calculator": {
        "description": "计算一个只含数字与 + - * / ( ) 的算术表达式，返回计算结果。",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "要计算的表达式，例如 (3 + 5) * 12。",
                },
            },
            "required": ["expression"],
        },
        "func": calculator,
    },
    "toggle_light": {
        "description": "打开或关闭某个房间的灯，返回操作后的状态。",
        "parameters": {
            "type": "object",
            "properties": {
                "room": {
                    "type": "string",
                    "description": "房间名，例如 客厅。",
                },
            },
            "required": ["room"],
        },
        "func": toggle_light,
    },
    "set_brightness": {
        "description": "把某个房间的灯调到指定亮度。",
        "parameters": {
            "type": "object",
            "properties": {
                "room": {
                    "type": "string",
                    "description": "房间名，例如 客厅。",
                },
                "level": {
                    "type": "integer",
                    "description": "目标亮度百分比，0 到 100。",
                },
            },
            "required": ["room", "level"],
        },
        "func": set_brightness,
    },
    "set_color": {
        "description": "把某个房间的灯换成指定颜色。",
        "parameters": {
            "type": "object",
            "properties": {
                "room": {
                    "type": "string",
                    "description": "房间名，例如 客厅。",
                },
                "color": {
                    "type": "string",
                    "description": "目标颜色，例如 红色。",
                },
            },
            "required": ["room", "color"],
        },
        "func": set_color,
    },
    "get_current_time": {
        "description": "获取当前时间。",
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "func": get_current_time,
    },
    "read_device": {
        "description": "按设备编号读取该设备的温度与振动读数。",
        "parameters": {
            "type": "object",
            "properties": {
                "device_id": {
                    "type": "string",
                    "description": "设备编号，例如 空压机-01、数控机床-01、传送带-01。",
                },
            },
            "required": ["device_id"],
        },
        "func": read_device,
    },
}


if __name__ == "__main__":
    print("===== 已登记工具 =====")
    for name, spec in TOOLS.items():
        print(f"- {name}：{spec['description']}")
        for pname, pinfo in spec["parameters"]["properties"].items():
            print(f"    参数 {pname}（{pinfo['type']}）：{pinfo['description']}")
    print(f"共 {len(TOOLS)} 个工具")
