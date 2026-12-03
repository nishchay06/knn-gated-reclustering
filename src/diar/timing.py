"""CPU timing helpers.

All clustering cost in this project is CPU time from ``time.process_time``.
Run with one BLAS thread (see ``single_thread_env``) so that the numbers
measure one core and do not depend on the machine's core count.
"""

import os
import resource
import time

import numpy as np

# Environment variables that limit numpy/scipy/torch CPU thread pools.
THREAD_ENV_VARS = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)


def single_thread_env():
    """Set the thread variables to 1.

    This has an effect only if it runs before numpy is imported for the
    first time in the process. The notebook calls it in its first cell.
    """
    for name in THREAD_ENV_VARS:
        os.environ[name] = "1"


class CpuTimer:
    """Context manager that measures CPU time and wall time in milliseconds.

    Example:
        with CpuTimer() as t:
            work()
        print(t.cpu_ms, t.wall_ms)
    """

    def __enter__(self):
        self._cpu0 = time.process_time()
        self._wall0 = time.perf_counter()
        return self

    def __exit__(self, *exc):
        self.cpu_ms = (time.process_time() - self._cpu0) * 1000.0
        self.wall_ms = (time.perf_counter() - self._wall0) * 1000.0
        return False


def summarize_ms(values):
    """Return mean, median, 95th percentile, max and total of a list of ms values."""
    arr = np.asarray(values, dtype=np.float64)
    if arr.size == 0:
        return {"n": 0, "mean": None, "p50": None, "p95": None, "max": None, "total": 0.0}
    return {
        "n": int(arr.size),
        "mean": float(arr.mean()),
        "p50": float(np.percentile(arr, 50)),
        "p95": float(np.percentile(arr, 95)),
        "max": float(arr.max()),
        "total": float(arr.sum()),
    }


def peak_rss_mb():
    """Peak resident memory of this process in MB (Linux reports KB)."""
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
