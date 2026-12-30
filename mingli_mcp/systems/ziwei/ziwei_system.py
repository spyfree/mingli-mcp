"""
紫微斗数系统实现

基于iztro-py库实现紫微斗数排盘和分析
"""

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from mingli_mcp.core.base_system import BaseFortuneSystem
from mingli_mcp.core.birth_clock import resolve_birth_clock
from mingli_mcp.core.exceptions import DependencyError, SystemError, ValidationError
from mingli_mcp.utils.fortune_time import lunar_month_segments
from mingli_mcp.utils.validators import SUPPORTED_LANGUAGES

from .formatter import ZiweiFormatter

logger = logging.getLogger(__name__)

try:
    from iztro_py import astro
    from iztro_py.i18n import t
    from iztro_py.utils.helpers import hour_to_time_index

    IZTRO_AVAILABLE = True
except ImportError:
    logger.warning("iztro-py not installed, ZiweiSystem will not work")
    IZTRO_AVAILABLE = False
    astro = None  # type: ignore
    hour_to_time_index = None  # type: ignore
    t = None  # type: ignore


class ZiweiSystem(BaseFortuneSystem):
    """紫微斗数系统实现"""

    # 十二宫位名称（中文，与 iztro-py 返回的名称保持一致）
    PALACES = [
        "命宫",
        "兄弟宫",
        "夫妻宫",
        "子女宫",
        "财帛宫",
        "疾厄宫",
        "迁移宫",
        "交友宫",  # 对应 iztro-py 的 friendsPalace，旧称"仆役宫"
        "官禄宫",
        "田宅宫",
        "福德宫",
        "父母宫",
    ]

    # 与 PALACES 同序的 iztro 宫位 key（与语言无关）
    PALACE_KEYS = [
        "soulPalace",
        "siblingsPalace",
        "spousePalace",
        "childrenPalace",
        "wealthPalace",
        "healthPalace",
        "surfacePalace",
        "friendsPalace",
        "careerPalace",
        "propertyPalace",
        "spiritPalace",
        "parentsPalace",
    ]

    PALACE_ALIASES = {
        "命": "命宫",
        "命宫": "命宫",
        "兄弟": "兄弟宫",
        "兄弟宫": "兄弟宫",
        "夫妻": "夫妻宫",
        "夫妻宫": "夫妻宫",
        "子女": "子女宫",
        "子女宫": "子女宫",
        "财帛": "财帛宫",
        "财帛宫": "财帛宫",
        "疾厄": "疾厄宫",
        "疾厄宫": "疾厄宫",
        "迁移": "迁移宫",
        "迁移宫": "迁移宫",
        "交友": "交友宫",
        "交友宫": "交友宫",
        "仆役": "交友宫",
        "仆役宫": "交友宫",
        "奴仆": "交友宫",
        "奴仆宫": "交友宫",
        "官禄": "官禄宫",
        "官禄宫": "官禄宫",
        "田宅": "田宅宫",
        "田宅宫": "田宅宫",
        "福德": "福德宫",
        "福德宫": "福德宫",
        "父母": "父母宫",
        "父母宫": "父母宫",
        # 常见俗称：模型和用户习惯按事项称呼宫位
        "事业": "官禄宫",
        "事业宫": "官禄宫",
        "朋友": "交友宫",
        "朋友宫": "交友宫",
        "健康": "疾厄宫",
        "财运": "财帛宫",
        "婚姻": "夫妻宫",
        "配偶": "夫妻宫",
        "soulPalace": "命宫",
        "siblingsPalace": "兄弟宫",
        "spousePalace": "夫妻宫",
        "childrenPalace": "子女宫",
        "wealthPalace": "财帛宫",
        "healthPalace": "疾厄宫",
        "surfacePalace": "迁移宫",
        "friendsPalace": "交友宫",
        "careerPalace": "官禄宫",
        "propertyPalace": "田宅宫",
        "spiritPalace": "福德宫",
        "parentsPalace": "父母宫",
    }

    _LOCALIZED_ALIASES: Optional[Dict[str, str]] = None

    def __init__(self):
        if not IZTRO_AVAILABLE:
            raise DependencyError(
                "iztro-py library is not installed. Please install it with: pip install iztro-py"
            )
        self.formatter = ZiweiFormatter()

    def get_system_name(self) -> str:
        return "紫微斗数"

    def get_system_version(self) -> str:
        try:
            import iztro_py

            return getattr(iztro_py, "__version__", "0.1.0")
        except Exception:
            return "0.1.0"

    def _convert_datetime_for_horoscope(self, dt: datetime) -> tuple:
        """
        转换 datetime 为 iztro-py horoscope 方法所需格式

        Args:
            dt: datetime 对象

        Returns:
            (date_str, hour_index) 元组
            - date_str: "YYYY-M-D" 格式（月和日不补零）
            - hour_index: 时辰索引 0-12（兼容早/晚子时）
        """
        # 格式化日期字符串，去掉月份和日期的前导零
        date_str = f"{dt.year}-{dt.month}-{dt.day}"

        # 与 iztro-py 保持一致：23 点是晚子时(12)，0 点是早子时(0)
        hour_index = hour_to_time_index(dt.hour)

        return date_str, hour_index

    @classmethod
    def _localized_palace_aliases(cls) -> Dict[str, str]:
        """iztro 各语言的宫位显示名（遷移、Thiên Di、career…）→ 规范名。

        模型读的是本地化命盘，常把看到的宫名原样传回来，这里全部认。
        英文、越南文不区分大小写。
        """
        if cls._LOCALIZED_ALIASES is None:
            aliases: Dict[str, str] = {}
            for language in SUPPORTED_LANGUAGES:
                for key, canonical in zip(cls.PALACE_KEYS, cls.PALACES):
                    aliases[t(f"palaces.{key}", language).casefold()] = canonical
            cls._LOCALIZED_ALIASES = aliases
        return cls._LOCALIZED_ALIASES

    def _normalize_palace_name(self, palace_name: str) -> str:
        """兼容旧版宫位名称、常见俗称、各语言显示名和内部英文宫位 ID。"""
        normalized = palace_name.strip()
        if normalized in self.PALACE_ALIASES:
            return self.PALACE_ALIASES[normalized]
        if not normalized.endswith("宫") and f"{normalized}宫" in self.PALACES:
            return f"{normalized}宫"
        return self._localized_palace_aliases().get(normalized.casefold(), normalized)

    def _invalid_palace_message(self, palace_name: str) -> str:
        """找不到宫位时给出可直接照做的纠正提示"""
        return (
            f"palace_name 无效：『{palace_name}』。可用值：{'、'.join(self.PALACES)}"
            "（也接受去掉『宫』字的写法，以及命盘里显示的本地化宫名）；"
            "常见俗称请换成规范名：事业→官禄宫，朋友→交友宫，健康→疾厄宫，"
            "财运→财帛宫，婚姻/配偶→夫妻宫，仆役/奴仆→交友宫"
        )

    def get_chart(self, birth_info: Dict[str, Any], language: str = "zh-CN") -> Dict[str, Any]:
        """
        获取紫微斗数排盘

        Args:
            birth_info: 生辰信息
            language: 输出语言

        Returns:
            排盘详细信息
        """
        self.validate_birth_info(birth_info)

        try:
            clock = resolve_birth_clock(birth_info)
            astrolabe = astro.by_solar(
                clock.chart.date().isoformat(), clock.index, birth_info["gender"]
            )

            # 设置语言
            astrolabe.set_language(language)

            # 格式化输出
            result = self.formatter.format_chart(astrolabe)
            result["birth_clock"] = clock.describe()
            return result

        except ValidationError:
            raise
        except ImportError as e:
            logger.error(f"Missing dependency for chart generation: {e}")
            raise DependencyError(f"依赖缺失: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error generating ziwei chart")
            raise SystemError(f"排盘失败: {str(e)}")

    def get_fortune(
        self,
        birth_info: Dict[str, Any],
        query_date: Optional[datetime] = None,
        language: str = "zh-CN",
    ) -> Dict[str, Any]:
        """
        获取紫微斗数运势（大限、流年、流月、流日、流时）

        Args:
            birth_info: 生辰信息
            query_date: 查询日期，默认当前时间
            language: 输出语言

        Returns:
            运势信息
        """
        self.validate_birth_info(birth_info)

        if query_date is None:
            query_date = datetime.now()

        try:
            clock = resolve_birth_clock(birth_info)
            astrolabe = astro.by_solar(
                clock.chart.date().isoformat(), clock.index, birth_info["gender"]
            )

            # 设置语言
            astrolabe.set_language(language)

            # 获取运势（iztro-py 需要日期字符串和时辰索引）
            date_str, hour_index = self._convert_datetime_for_horoscope(query_date)
            horoscope = astrolabe.horoscope(date_str, hour_index)

            # 格式化输出
            return self.formatter.format_fortune(horoscope, query_date, language)

        except ValidationError:
            raise
        except ImportError as e:
            logger.error(f"Missing dependency for fortune generation: {e}")
            raise DependencyError(f"依赖缺失: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error generating ziwei fortune")
            raise SystemError(f"运势查询失败: {str(e)}")

    def get_year_months(
        self, birth_info: Dict[str, Any], year: int, language: str = "zh-CN"
    ) -> List[Dict[str, Any]]:
        """与公历年重叠的农历流月：流月命宫落入的本命宫位、四化及其所在本命宫位"""
        self.validate_birth_info(birth_info)
        try:
            clock = resolve_birth_clock(birth_info)
            astrolabe = astro.by_solar(
                clock.chart.date().isoformat(), clock.index, birth_info["gender"]
            )
            months: List[Dict[str, Any]] = []
            for start, end, label in lunar_month_segments(year):
                date_str, hour_index = self._convert_datetime_for_horoscope(start)
                monthly = astrolabe.horoscope(date_str, hour_index).monthly
                months.append(
                    {
                        "lunar_month": label,
                        "valid_from": start.strftime("%Y-%m-%d"),
                        "valid_until_exclusive": end.strftime("%Y-%m-%d"),
                        **self.formatter.format_month(monthly, astrolabe, language),
                    }
                )
            return months
        except ImportError as e:
            logger.error(f"Missing dependency for monthly fortune: {e}")
            raise DependencyError(f"依赖缺失: {str(e)}")
        except Exception as e:
            logger.exception("Unexpected error generating ziwei months")
            raise SystemError(f"流月查询失败: {str(e)}")

    def analyze_palace(
        self, birth_info: Dict[str, Any], palace_name: str, language: str = "zh-CN"
    ) -> Dict[str, Any]:
        """
        分析特定宫位

        Args:
            birth_info: 生辰信息
            palace_name: 宫位名称（中文，如"命宫"）
            language: 输出语言

        Returns:
            宫位详细分析
        """
        requested_name = palace_name
        palace_name = self._normalize_palace_name(palace_name)
        if palace_name not in self.PALACES:
            raise ValidationError(self._invalid_palace_message(requested_name))

        self.validate_birth_info(birth_info)

        try:
            # 宫位名随 language 本地化（zh-TW「遷移」、vi-VN「Thiên Di」），不能按名字
            # 在本地化盘上匹配；按与语言无关的宫位 key 定位。
            palace_key = self.PALACE_KEYS[self.PALACES.index(palace_name)]
            chart = self.get_chart(birth_info, language)
            target_palace = next(
                (palace for palace in chart["palaces"] if palace["key"] == palace_key), None
            )
            if target_palace is None:
                raise SystemError(f"未找到宫位: {palace_name}")

            # 格式化宫位分析
            return self.formatter.format_palace_analysis(target_palace, chart["basic_info"])

        except (ValidationError, SystemError):
            raise
        except Exception as e:
            logger.exception("Unexpected error analyzing palace")
            raise SystemError(f"宫位分析失败: {str(e)}")

    def get_supported_palaces(self) -> list:
        """返回支持的宫位列表"""
        return self.PALACES.copy()

    def get_capabilities(self) -> Dict[str, bool]:
        """返回系统功能支持"""
        return {
            "chart": True,
            "fortune": True,
            "palace_analysis": True,
            "compatibility": False,  # 暂不支持合盘
            "transit": False,  # 暂不支持推运
        }
