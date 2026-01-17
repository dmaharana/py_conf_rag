import asyncio
import time
from typing import Callable, Any, Optional
from functools import wraps

def retry_with_backoff(
    max_retries: int = 5,
    base_delay: int = 1000,
    exponential_base: int = 2
):
    """Decorator for retrying with exponential backoff"""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            last_exception = None

            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    delay = (base_delay / 1000) * (exponential_base ** attempt)
                    await asyncio.sleep(delay)
            
            raise last_exception

        return wrapper
    
    return decorator
