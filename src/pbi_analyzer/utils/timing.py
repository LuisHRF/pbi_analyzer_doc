from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Iterator, Optional

@contextmanager
def timed_selector(name: str, sink=None) -> Iterator[None]:
    start = time.perf_counter()
    try:
        yield start
    finally:
        elapsed = time.perf_counter() - start
        if sink:
            sink(name, elapsed)
        else:
            print(f"{name} took {elapsed:.3f} seconds")