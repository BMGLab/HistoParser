"""Lightweight runtime & peak-memory measurement for pipeline stages."""
from __future__ import annotations

import time
import tracemalloc
from collections.abc import Callable
from contextlib import contextmanager


@contextmanager
def measure(label: str, records: list[dict]):
    """Context manager timing a block and recording wall time + peak Python memory."""
    tracemalloc.start()
    t0 = time.perf_counter()
    cpu0 = time.process_time()
    try:
        yield
    finally:
        wall = time.perf_counter() - t0
        cpu = time.process_time() - cpu0
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        records.append({
            "stage": label,
            "wall_sec": round(wall, 4),
            "cpu_sec": round(cpu, 4),
            "peak_python_mem_mb": round(peak / 1e6, 3),
        })


def timed_repeat(fn: Callable[[], object], *, repeats: int = 3, warmup: int = 1) -> dict:
    """Run ``fn`` with warmup + timed repeats; return timing summary."""
    for _ in range(warmup):
        fn()
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    import statistics
    return {
        "repeats": repeats,
        "wall_sec_mean": round(statistics.mean(times), 4),
        "wall_sec_stdev": round(statistics.stdev(times), 4) if repeats > 1 else 0.0,
        "wall_sec_min": round(min(times), 4),
    }
