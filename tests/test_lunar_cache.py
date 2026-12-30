"""历法年表缓存：不改变任何结果，也不再逐次重算。"""

from lunar_python import LunarYear, Solar

import mingli_mcp.utils.fortune_time  # noqa: F401  (installs the cache)
from mingli_mcp.mcp_server.tools.bazi_handlers import handle_get_bazi_fortune
from mingli_mcp.mcp_server.tools.ziwei_handlers import handle_get_ziwei_fortune
from mingli_mcp.utils.lunar_cache import install_lunar_year_cache


def test_cached_years_equal_freshly_computed_years():
    for year in range(1899, 2102):
        cached, fresh = LunarYear.fromYear(year), LunarYear(year)
        assert cached.getJieQiJulianDays() == fresh.getJieQiJulianDays()
        assert [
            (m.getYear(), m.getMonth(), m.getDayCount(), m.getFirstJulianDay())
            for m in cached.getMonths()
        ] == [
            (m.getYear(), m.getMonth(), m.getDayCount(), m.getFirstJulianDay())
            for m in fresh.getMonths()
        ]


def test_reading_dates_does_not_change_a_cached_year():
    before = [(m.getMonth(), m.getFirstJulianDay()) for m in LunarYear.fromYear(2028).getMonths()]
    for month in range(1, 13):
        lunar = Solar.fromYmd(2028, month, 15).getLunar()
        lunar.next(40).getJieQiTable()
        lunar.getEightChar().getYun(1).getDaYun()
    after = [(m.getMonth(), m.getFirstJulianDay()) for m in LunarYear.fromYear(2028).getMonths()]
    assert before == after


def test_a_repeated_range_query_computes_no_year_twice():
    args = dict(birth_date="1990-06-15", time_index=6, gender="男", format="json")
    args.update(query_year=2026, query_year_end=2027, include_months=True)
    install_lunar_year_cache()  # 重复安装不会丢掉已有缓存
    for handler in (handle_get_bazi_fortune, handle_get_ziwei_fortune):
        first = handler(args)
        misses = LunarYear.fromYear.cache_info().misses
        assert handler(args) == first
        assert LunarYear.fromYear.cache_info().misses == misses
