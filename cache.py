import time, asyncio, contextlib
from typing import Any, Dict, Optional, Tuple

class TTLCache:
    def __init__(self):
        self._store: Dict[str, Tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item: return None
        exp, val = item
        if exp < time.time():
            self._store.pop(key, None); return None
        return val

    def set(self, key: str, value: Any, ttl: int):
        self._store[key] = (time.time() + ttl, value)

CACHE = TTLCache()

def cache_key(name: str, **kwargs) -> str:
    return name + ":" + "|".join(f"{k}={v}" for k,v in sorted(kwargs.items()))

async def speculative_best(tool_coro, llm_coro, accept=lambda s: len(s)>0) -> str:
    done, pending = await asyncio.wait(
        {asyncio.create_task(tool_coro), asyncio.create_task(llm_coro)},
        return_when=asyncio.FIRST_COMPLETED
    )
    for task in done:
        try:
            result = task.result()
            if accept(result):
                for p in pending:
                    p.cancel()
                    with contextlib.suppress(asyncio.CancelledError): await p
                return result
        except Exception:
            pass
    for p in pending:
        with contextlib.suppress(asyncio.CancelledError):
            r = await p
            if accept(r): return r
    raise RuntimeError("Speculative execution failed both paths.")
