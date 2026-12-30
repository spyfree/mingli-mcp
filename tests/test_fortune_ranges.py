"""一次查多年、附带逐月：结果必须与逐年、逐日查询完全一致。"""

import json
from datetime import datetime, timedelta

import pytest
from iztro_py import astro
from lunar_python import Solar

from mingli_mcp.core.exceptions import ValidationError
from mingli_mcp.mcp_server.tools.bazi_handlers import handle_get_bazi_chart, handle_get_bazi_fortune
from mingli_mcp.mcp_server.tools.ziwei_handlers import (
    handle_get_ziwei_chart,
    handle_get_ziwei_fortune,
)

ARGS = dict(birth_date="1990-06-15", time_index=6, gender="男", format="json")
HANDLERS = [handle_get_bazi_fortune, handle_get_ziwei_fortune]


def query(handler, **extra):
    return json.loads(handler(dict(ARGS, **extra)))


def days(start, end):
    day, stop = datetime.fromisoformat(start), datetime.fromisoformat(end)
    while day < stop:
        yield day
        day += timedelta(days=1)


def assert_covers_year(months, year):
    assert months[0]["valid_from"] <= f"{year}-01-01" < months[0]["valid_until_exclusive"]
    assert months[-1]["valid_from"] <= f"{year}-12-31" < months[-1]["valid_until_exclusive"]
    for left, right in zip(months, months[1:]):
        assert left["valid_until_exclusive"] == right["valid_from"]


# 2027 平年；2028 闰五月；2033 闰十一月（跨年）；2034 年初承接 2033 闰月
@pytest.mark.parametrize("year", [2027, 2028, 2033, 2034])
def test_ziwei_months_match_every_single_day(year):
    months = query(handle_get_ziwei_fortune, query_year=year, include_months=True)["months"]
    assert_covers_year(months, year)
    chart = json.loads(handle_get_ziwei_chart(ARGS))
    star_palace = {
        star["name_zh"]: palace["name_zh"]
        for palace in chart["palaces"]
        for star in [*palace["major_stars"], *palace["minor_stars"]]
    }
    astrolabe = astro.by_solar("1990-6-15", 6, "男")
    previous = None
    for month in months:
        expected = query(handle_get_ziwei_fortune, query_date=month["valid_from"])["monthly"]
        assert month["heavenly_stem"] == expected["heavenly_stem_zh"]
        assert month["earthly_branch"] == expected["earthly_branch_zh"]
        assert month["mutagen"] == expected["mutagen"]
        assert month["natal_palace_zh"] == chart["palaces"][expected["index"]]["name_zh"]
        assert month["transformations_zh"] == [
            f"{star}化{kind}→{star_palace[star]}"
            for star, kind in zip(expected["mutagen_zh"], "禄权科忌")
        ]
        seen = {
            (m.index, m.heavenly_stem, m.earthly_branch)
            for day in days(month["valid_from"], month["valid_until_exclusive"])
            for m in [astrolabe.horoscope(day.strftime("%Y-%m-%d"), 6).monthly]
        }
        assert len(seen) == 1
        assert seen != previous
        previous = seen


@pytest.mark.parametrize("year", [1901, 2026, 2027, 2028, 2099])
def test_bazi_months_match_every_single_day(year):
    args = dict(ARGS, birth_date="1900-06-15") if year == 1901 else ARGS
    if year == 2099:
        args = dict(ARGS, birth_date="2020-06-15")
    result = json.loads(handle_get_bazi_fortune(dict(args, query_year=year, include_months=True)))
    months = result["months"]
    assert len(months) == 13
    assert_covers_year(months, year)
    for month in months:
        for day in days(month["valid_from"], month["valid_until_exclusive"]):
            lunar = Solar.fromYmd(day.year, day.month, day.day).getLunar()
            assert lunar.getMonthInGanZhi() == month["gan_zhi"]
            assert lunar.getYearInGanZhiByLiChun() == month["liu_nian"]


def test_bazi_month_facts_for_a_known_chart():
    # 庚午 壬午 辛亥 甲午；2027 丁未年戊申月（立秋 8-8 起）
    pillars = json.loads(handle_get_bazi_chart(ARGS))["pillars"]
    assert [pillars[k]["pillar"] for k in ("year", "month", "day", "hour")] == [
        "庚午",
        "壬午",
        "辛亥",
        "甲午",
    ]
    months = query(handle_get_bazi_fortune, query_year=2027, include_months=True)["months"]
    august = next(month for month in months if month["term"] == "立秋")
    assert (august["gan_zhi"], august["valid_from"]) == ("戊申", "2027-08-08")
    assert august["valid_until_exclusive"] == "2027-09-08"
    assert august["deities"]["gan"] == "正印"
    assert "地支六害：日柱亥、流月申" in august["relations"]
    march = next(month for month in months if month["gan_zhi"] == "癸卯")
    assert "地支三合（木）：日柱亥、流月卯、流年未" in march["relations"]


@pytest.mark.parametrize("handler", HANDLERS)
def test_year_range_equals_separate_year_queries(handler):
    merged = query(handler, query_year=2026, query_year_end=2030)
    assert merged["query_scope"] == "calendar_years"
    assert [year["query_year"] for year in merged["years"]] == list(range(2026, 2031))
    for year in merged["years"]:
        single = query(handler, query_year=year["query_year"])
        assert len(year["periods"]) == 2
        for got, want in zip(year["periods"], single["periods"]):
            relations = want.pop("relations_with_natal", None)
            summary = got.pop("relations_summary", None)
            assert got == want
            assert (summary is None) == (relations is None)
            assert relations is None or len(summary) == len(relations)


@pytest.mark.parametrize("handler", HANDLERS)
def test_months_attach_to_each_year_and_leave_the_annual_payload_alone(handler):
    plain = query(handler, query_year=2027)
    with_months = query(handler, query_year=2027, include_months=True)
    months = with_months.pop("months")
    assert "不含" in with_months.pop("months_note")
    for key in ("day_master", "qi_yun", "da_yun_direction", "da_yun_list"):
        with_months.pop(key, None)
    assert with_months == plain
    merged = query(handler, query_year=2027, query_year_end=2028, include_months=True)
    assert merged["years"][0]["months"] == months
    assert_covers_year(merged["years"][1]["months"], 2028)


@pytest.mark.parametrize("handler", HANDLERS)
@pytest.mark.parametrize(
    "extra",
    [
        dict(query_year_end=2028),
        dict(include_months=True),
        dict(query_date="2027-05-01", include_months=True),
        dict(query_year=2028, query_year_end=2027),
        dict(query_year=2027, query_year_end=2037),
        dict(query_year=2027, query_year_end="2028"),
        dict(query_year=2027, query_year_end=2101),
        dict(query_year=2027, query_year_end=2029, include_months=True),
        dict(query_year=2027, include_months="yes"),
    ],
)
def test_invalid_ranges_are_rejected(handler, extra):
    with pytest.raises(ValidationError):
        handler(dict(ARGS, **extra))


@pytest.mark.parametrize("handler", HANDLERS)
def test_range_markdown_names_both_years(handler):
    text = handler(dict(ARGS, format="markdown", query_year=2027, query_year_end=2028))
    assert text.startswith("# 2027–2028 公历全年运势")


@pytest.mark.parametrize("extra", [dict(include_months=True), dict(query_year_end=2029)])
def test_bazi_ranges_carry_the_same_da_yun_table_as_a_date_query(extra):
    merged = query(handle_get_bazi_fortune, query_year=2027, **extra)
    dated = query(handle_get_bazi_fortune, query_date="2027-06-01")
    assert merged["day_master"] == dated["day_master"]
    assert merged["qi_yun"] == dated["qi_yun"]
    assert merged["da_yun_direction"] == dated["da_yun_direction"]
    assert len(merged["da_yun_list"]) == len(dated["da_yun_list"])
    for got, want in zip(merged["da_yun_list"], dated["da_yun_list"]):
        assert got == {
            **{key: want[key] for key in got if key != "deities"},
            "deities": got["deities"],
        }
        assert got["deities"] == want.get("deities", {})
