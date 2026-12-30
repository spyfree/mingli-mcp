"""Date-level fortune boundaries and explicit calendar-year queries.

The public tools accept dates (not instants). BaZi retains its existing
Li-Chun-day convention; Ziwei follows the lunar new year in iztro-py 0.5.
"""

from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Tuple

from lunar_python import Lunar, LunarYear, Solar

from mingli_mcp.core.exceptions import ValidationError
from mingli_mcp.utils.lunar_cache import install_lunar_year_cache
from mingli_mcp.utils.validators import MAX_YEAR, MIN_YEAR

install_lunar_year_cache()

LUNAR_MONTHS = ["正月", "二月", "三月", "四月", "五月", "六月"]
LUNAR_MONTHS += ["七月", "八月", "九月", "十月", "十一月", "十二月"]

MAX_YEARS_PER_QUERY = 10
MAX_YEARS_WITH_MONTHS = 2
MONTHS_NOTES = {
    "bazi": (
        "months 为与该公历年重叠的节气月，按交节日换月，valid_from 起、valid_until_exclusive 止（不含）。"
        "首尾两月可能跨入相邻公历年。relations 只列出流月与命局、大运、流年构成的组合，不判断合化成败。"
    ),
    "ziwei": (
        "months 为与该公历年重叠的农历流月，按农历月换月，valid_from 起、valid_until_exclusive 止（不含）。"
        "闰月前十五日随本月，十六日起随下月。natal_palace_zh 是流月命宫落入的本命宫位；"
        "mutagen_palaces_zh 依次是禄、权、科、忌所在的本命宫位。"
    ),
}


def year_boundary(year: int, system: str) -> datetime:
    if system == "bazi":
        solar = Solar.fromYmd(year, 6, 1).getLunar().getJieQiTable()["立春"]
    else:
        solar = Lunar.fromYmd(year, 1, 1).getSolar()
    return datetime(solar.getYear(), solar.getMonth(), solar.getDay())


def lunar_month_segments(year: int) -> List[Tuple[datetime, datetime, str]]:
    """与公历年重叠的紫微流月区间：(起, 止（不含）, 农历月名)

    iztro 按农历月换流月，闰月前十五日随本月、十六日起随下月，故闰月并入前后两段。
    """
    starts: List[Tuple[datetime, str]] = []
    for lunar_year in (year - 1, year):
        for month in LunarYear.fromYear(lunar_year).getMonthsInYear():
            number, first = month.getMonth(), Solar.fromJulianDay(month.getFirstJulianDay())
            begin = datetime(first.getYear(), first.getMonth(), first.getDay())
            if number < 0:
                number = number * -1 + 1
                begin += timedelta(days=15)
                if number > 12:
                    continue
            elif starts and starts[-1][1] == LUNAR_MONTHS[number - 1]:
                continue  # 已由上个闰月的后半段开始
            starts.append((begin, LUNAR_MONTHS[number - 1]))
    starts.append((year_boundary(year + 1, "ziwei"), LUNAR_MONTHS[0]))
    first_day, next_year = datetime(year, 1, 1), datetime(year + 1, 1, 1)
    return [
        (begin, end, label)
        for (begin, label), (end, _) in zip(starts, starts[1:])
        if end > first_day and begin < next_year
    ]


def fortune_time_basis(query_date: datetime, system: str) -> Dict[str, Any]:
    date = query_date.replace(hour=0, minute=0, second=0, microsecond=0)
    year = date.year if date >= year_boundary(date.year, system) else date.year - 1
    return {
        "query_scope": "date",
        "calendar_year": date.year,
        "effective_year": year,
        "year_boundary": "li_chun_day" if system == "bazi" else "lunar_new_year",
        "precision": "date",
        "valid_from": year_boundary(year, system).strftime("%Y-%m-%d"),
        "valid_until_exclusive": year_boundary(year + 1, system).strftime("%Y-%m-%d"),
        "note": "有效区间仅描述流年干支，不代表月、日运势或整个公历年；八字按立春日换年，紫微按农历正月初一换年。",
    }


def calendar_year_fortune(
    year: Any, system: str, get_fortune: Callable[[datetime], Dict[str, Any]]
) -> Dict[str, Any]:
    if type(year) is not int or not MIN_YEAR <= year <= MAX_YEAR:
        raise ValidationError(f"query_year 必须是 {MIN_YEAR}–{MAX_YEAR} 的整数")
    boundaries = [datetime(year, 1, 1), year_boundary(year, system), datetime(year + 1, 1, 1)]
    periods = []
    for start, end in zip(boundaries, boundaries[1:]):
        result = get_fortune(start)
        # A yearly query intentionally provides no day/month evidence. Avoid
        # duplicating natal charts and making a representative day look annual.
        keys = (
            ("liu_nian", "da_yun", "relations_with_natal")
            if system == "bazi"
            else ("yearly", "decadal")
        )
        periods.append(
            {
                "valid_from": start.strftime("%Y-%m-%d"),
                "valid_until_exclusive": end.strftime("%Y-%m-%d"),
                "time_basis": result["time_basis"],
                **{key: result[key] for key in keys if key in result},
            }
        )
    return {
        "query_scope": "calendar_year",
        "query_year": year,
        "periods": periods,
        "note": "公历全年按换年边界分段。各段流年分别解释，不得用年初干支代表全年；大运为各段起始日期的背景，不提供日月运势。",
    }


def _da_yun_table(fortune: Dict[str, Any]) -> Dict[str, Any]:
    """大运总表：多年 / 逐月查询一并给出，不必再按日期另查一次"""
    keys = ("index", "gan_zhi", "start_age", "end_age", "start_year", "end_year", "is_pre_start")
    return {
        "day_master": fortune["day_master"],
        "qi_yun": fortune["qi_yun"],
        "da_yun_direction": fortune["da_yun_direction"],
        "da_yun_list": [
            {**{key: row[key] for key in keys}, "deities": row.get("deities", {})}
            for row in fortune["da_yun_list"]
        ],
    }


def query_fortune_years(
    args: Dict[str, Any],
    system: str,
    get_fortune: Callable[[datetime], Dict[str, Any]],
    get_months: Callable[[int], List[Dict[str, Any]]],
    summarize_relations: Optional[Callable[[List[Dict[str, Any]]], List[str]]] = None,
) -> Dict[str, Any]:
    """Answer a query_year request, optionally spanning years or listing months.

    One call replaces the per-year and per-month calls a comparison used to need.
    Without the new arguments the result is exactly the single-year payload.
    """
    start = args["query_year"]
    end = args.get("query_year_end")
    months = args.get("include_months", False)
    if type(months) is not bool:
        raise ValidationError("include_months 必须是 true 或 false")
    first = calendar_year_fortune(start, system, get_fortune)
    background = (
        _da_yun_table(get_fortune(year_boundary(start, system)))
        if system == "bazi" and (months or end is not None)
        else {}
    )
    if end is None:
        if months:
            first.update(background)
            first["months"] = get_months(start)
            first["months_note"] = MONTHS_NOTES[system]
        return first
    if type(end) is not int or not MIN_YEAR <= end <= MAX_YEAR:
        raise ValidationError(f"query_year_end 必须是 {MIN_YEAR}–{MAX_YEAR} 的整数")
    if end < start:
        raise ValidationError("query_year_end 不能早于 query_year")
    if end - start >= MAX_YEARS_PER_QUERY:
        raise ValidationError(f"一次最多查询 {MAX_YEARS_PER_QUERY} 个公历年")
    if months and end - start >= MAX_YEARS_WITH_MONTHS:
        raise ValidationError(f"include_months 一次最多覆盖 {MAX_YEARS_WITH_MONTHS} 个公历年")

    years = []
    for year in range(start, end + 1):
        result = first if year == start else calendar_year_fortune(year, system, get_fortune)
        periods = result["periods"]
        if summarize_relations:
            for period in periods:
                period["relations_summary"] = summarize_relations(
                    period.pop("relations_with_natal", [])
                )
        entry = {"query_scope": "calendar_year", "query_year": year, "periods": periods}
        if months:
            entry["months"] = get_months(year)
        years.append(entry)
    return {
        "query_scope": "calendar_years",
        "query_year": start,
        "query_year_end": end,
        **background,
        "years": years,
        "note": first["note"],
        **({"months_note": MONTHS_NOTES[system]} if months else {}),
    }


def annual_markdown(result: Dict[str, Any]) -> str:
    import json

    title = str(result["query_year"])
    if "query_year_end" in result:
        title += f"–{result['query_year_end']}"
    return (
        f"# {title} 公历全年运势（分段）\n\n{result['note']}\n\n```json\n"
        + json.dumps(result, ensure_ascii=False, indent=2)
        + "\n```"
    )
