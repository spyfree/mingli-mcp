"""
MCP Tool definitions.

This module contains all tool schema definitions for the MCP server.
"""

from typing import Any, Dict, List

# 真太阳时修正相关的可选参数（紫微各工具共享）
_SOLAR_TIME_PROPERTIES: Dict[str, Any] = {
    "longitude": {
        "type": "number",
        "description": "出生地经度，用于真太阳时修正",
        "minimum": -180,
        "maximum": 180,
    },
    "latitude": {
        "type": "number",
        "description": "出生地纬度",
        "minimum": -90,
        "maximum": 90,
    },
    "use_solar_time": {
        "type": "boolean",
        "default": False,
        "description": "是否启用真太阳时修正",
    },
    "birth_hour": {
        "type": "integer",
        "description": "出生地原始钟表小时（0-23），与 birth_minute 一起传入，优先于时辰估算",
        "minimum": 0,
        "maximum": 23,
    },
    "birth_minute": {
        "type": "integer",
        "description": "原始钟表分钟（0-59），交节判断使用出生瞬间，日期和时辰由服务端修正",
        "minimum": 0,
        "maximum": 59,
    },
    "utc_offset": {
        "type": "number",
        "description": (
            "出生时出生地的 UTC 偏移（小时，含夏令时，可为小数，如纽约冬季 -5、夏令时 -4，"
            "印度 5.5）。出生在中国以外时务必传入：八字年柱、月柱按出生瞬间与交节时刻比较，"
            "缺省按东八区（北京时间）理解输入时间。真太阳时也以 utc_offset×15° 为标准经线"
        ),
        "minimum": -12,
        "maximum": 14,
    },
}

# 一次取齐多年或逐月，免得逐年、逐月重复调用（两个运势工具共享）
_YEAR_RANGE_PROPERTIES: Dict[str, Any] = {
    "query_year_end": {
        "type": "integer",
        "minimum": 1900,
        "maximum": 2100,
        "description": (
            "比较多个年份时，与 query_year 一起给出结束年份（含），一次返回每年的分段流年，"
            "最多 10 年；不要逐年重复调用"
        ),
    },
    "include_months": {
        "type": "boolean",
        "default": False,
        "description": (
            "为 true 时在全年结果里附上逐月流月（含起止日期），回答“哪个月”只需一次调用；"
            "只能和 query_year 一起使用，最多覆盖 2 年"
        ),
    },
}

# 出生日期：birth_date 为规范名；date 是 get_ziwei_chart / get_bazi_chart 的旧参数名，
# 所有工具都接受它作别名（见 tools/arguments.py），不能删除
_BIRTH_DATE_PROPERTIES: Dict[str, Any] = {
    "birth_date": {
        "type": "string",
        "description": "出生日期，格式：YYYY-MM-DD，例如：2000-08-16",
    },
    "date": {
        "type": "string",
        "description": "已弃用，仍接受：birth_date 的旧名。请改用 birth_date；两者都给且取值不同会报错",
    },
}

_TOOL_TITLES = {
    "get_ziwei_chart": "紫微斗数本命排盘",
    "get_ziwei_fortune": "紫微斗数运势",
    "analyze_ziwei_palace": "紫微斗数宫位分析",
    "list_fortune_systems": "查看可用命理系统",
    "get_bazi_chart": "八字四柱排盘",
    "get_bazi_fortune": "八字流年运势",
    "analyze_bazi_element": "八字五行分析",
}


def get_ziwei_chart_definition() -> Dict[str, Any]:
    """Get definition for get_ziwei_chart tool"""
    return {
        "name": "get_ziwei_chart",
        "description": (
            "获取紫微斗数排盘信息，包含命盘十二宫、主星、辅星、四化等详细信息。"
            "注意：返回的『农历干支』按农历年月，"
            "与 get_bazi_chart 按立春/节令换年月的八字四柱口径不同，"
            "年或月边界附近的差异不等于排盘错误"
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                    "description": "性别：男 或 女",
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                    "description": "历法类型：solar(阳历) 或 lunar(农历)",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                    "description": "是否为闰月（仅当calendar=lunar时有效）",
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender"],
        },
    }


def get_ziwei_fortune_definition() -> Dict[str, Any]:
    """Get definition for get_ziwei_fortune tool"""
    return {
        "name": "get_ziwei_fortune",
        "description": (
            "获取紫微斗数运势信息。query_date 返回当日的大限、流年、流月、流日、流时；"
            "query_year 返回全年流年，可加 include_months 附上十二流月、"
            "加 query_year_end 一次比较多年"
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                    "description": "性别：男 或 女",
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                },
                "query_year": {
                    "type": "integer",
                    "minimum": 1900,
                    "maximum": 2100,
                    "description": "公历全年分析使用此字段，按换年边界返回分段流年；与 query_date 互斥。",
                },
                **_YEAR_RANGE_PROPERTIES,
                "query_date": {
                    "type": "string",
                    "description": "具体日期 YYYY-MM-DD，与 query_year 互斥。日期结果不得当作全年结论。",
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender"],
        },
    }


def get_analyze_ziwei_palace_definition() -> Dict[str, Any]:
    """Get definition for analyze_ziwei_palace tool"""
    return {
        "name": "analyze_ziwei_palace",
        "description": "分析紫微斗数特定宫位的详细信息",
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                },
                "palace_name": {
                    "type": "string",
                    "enum": [
                        "命宫",
                        "兄弟宫",
                        "夫妻宫",
                        "子女宫",
                        "财帛宫",
                        "疾厄宫",
                        "迁移宫",
                        "交友宫",
                        "官禄宫",
                        "田宅宫",
                        "福德宫",
                        "父母宫",
                    ],
                    "description": (
                        "要分析的宫位名称。服务端也兼容旧写法（如'财帛'、'官禄'、'仆役/奴仆'）、"
                        "命盘里显示的本地化宫名（如'官祿'、'Quan Lộc'）和常见俗称"
                        "（事业→官禄宫、朋友→交友宫、健康→疾厄宫、财运→财帛宫、婚姻/配偶→夫妻宫）"
                    ),
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender", "palace_name"],
        },
    }


def get_list_fortune_systems_definition() -> Dict[str, Any]:
    """Get definition for list_fortune_systems tool"""
    return {
        "name": "list_fortune_systems",
        "description": "列出所有可用的命理系统（紫微斗数、八字、占星等）",
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "detailed": {
                    "type": "boolean",
                    "description": "是否输出更详细信息",
                    "default": False,
                }
            },
            "required": [],
            "additionalProperties": False,
        },
    }


def get_bazi_chart_definition() -> Dict[str, Any]:
    """Get definition for get_bazi_chart tool"""
    return {
        "name": "get_bazi_chart",
        "description": (
            "获取八字（四柱）排盘信息，包含年月日时四柱、天干十神、"
            "地支藏干及藏干十神、五行分布等详细信息"
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender"],
        },
    }


def get_bazi_fortune_definition() -> Dict[str, Any]:
    """Get definition for get_bazi_fortune tool"""
    return {
        "name": "get_bazi_fortune",
        "description": (
            "获取八字运势信息，包含起运时间、顺逆排、十步大运干支及其十神、"
            "当前所处大运、流年干支与十神等完整推演结果；query_year 可加 include_months "
            "附上十二节气月、加 query_year_end 一次比较多年"
        ),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                },
                "query_year": {
                    "type": "integer",
                    "minimum": 1900,
                    "maximum": 2100,
                    "description": "公历全年分析使用此字段，按换年边界返回分段流年；与 query_date 互斥。",
                },
                **_YEAR_RANGE_PROPERTIES,
                "query_date": {
                    "type": "string",
                    "description": "具体日期 YYYY-MM-DD，与 query_year 互斥。日期结果不得当作全年结论。",
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender"],
        },
    }


def get_analyze_bazi_element_definition() -> Dict[str, Any]:
    """Get definition for analyze_bazi_element tool"""
    return {
        "name": "analyze_bazi_element",
        "description": "分析八字五行强弱，包含五行分数、平衡度、缺失五行等",
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                **_BIRTH_DATE_PROPERTIES,
                "time_index": {
                    "type": "integer",
                    "description": "出生地钟表时辰序号（0-12），不要预先修正",
                    "minimum": 0,
                    "maximum": 12,
                },
                "gender": {
                    "type": "string",
                    "enum": ["男", "女"],
                },
                "calendar": {
                    "type": "string",
                    "enum": ["solar", "lunar"],
                    "default": "solar",
                },
                "is_leap_month": {
                    "type": "boolean",
                    "default": False,
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "markdown",
                },
                "language": {
                    "type": "string",
                    "enum": ["zh-CN", "zh-TW", "en-US", "ja-JP", "ko-KR", "vi-VN"],
                    "default": "zh-CN",
                },
                **_SOLAR_TIME_PROPERTIES,
            },
            "required": ["birth_date", "time_index", "gender"],
        },
    }


def get_all_tool_definitions() -> List[Dict[str, Any]]:
    """Get all tool definitions"""
    tools = [
        get_ziwei_chart_definition(),
        get_ziwei_fortune_definition(),
        get_analyze_ziwei_palace_definition(),
        get_list_fortune_systems_definition(),
        get_bazi_chart_definition(),
        get_bazi_fortune_definition(),
        get_analyze_bazi_element_definition(),
    ]
    for tool in tools:
        tool["title"] = _TOOL_TITLES[tool["name"]]
        tool["annotations"]["openWorldHint"] = False
        tool["inputSchema"]["additionalProperties"] = False
    return tools
