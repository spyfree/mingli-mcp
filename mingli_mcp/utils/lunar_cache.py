"""Keep more than one lunar year in memory.

lunar_python computes a year's solar terms and new moons astronomically (about 5 ms on
a fast core) but remembers only the last year it built. A chart touches several years in
turn, so every request recomputed them again and again; on the small hosted container a
multi-year query took tens of seconds. Year tables never change, so cache them.
"""

from functools import lru_cache

from lunar_python import LunarYear

# 1900–2100 plus the neighbouring years that boundary lookups touch
MAX_CACHED_YEARS = 256


def install_lunar_year_cache() -> None:
    """Replace LunarYear.fromYear with a bounded, thread-safe cache (idempotent)."""
    if hasattr(LunarYear.fromYear, "cache_info"):
        return
    LunarYear.fromYear = staticmethod(lru_cache(maxsize=MAX_CACHED_YEARS)(LunarYear))
