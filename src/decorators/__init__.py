"""
Advanced decorator implementations for caching, rate limiting, and performance monitoring.
"""

import time
import functools
import threading
from collections import OrderedDict
from datetime import datetime, timedelta
from typing import Any, Callable, Optional, Dict
import logging

logger = logging.getLogger(__name__)


class LRUCache:
    """Thread-safe LRU cache implementation with TTL support."""
    
    def __init__(self, max_size: int = 128, ttl: int = 3600):
        self.max_size = max_size
        self.ttl = ttl
        self.cache: OrderedDict = OrderedDict()
        self.timestamps: Dict[str, datetime] = {}
        self.lock = threading.RLock()
        self.hits = 0
        self.misses = 0
    
    def get(self, key: str) -> Optional[Any]:
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            # Check TTL
            if datetime.now() - self.timestamps[key] > timedelta(seconds=self.ttl):
                del self.cache[key]
                del self.timestamps[key]
                self.misses += 1
                return None
            
            # Move to end (most recently used)
            self.cache.move_to_end(key)
            self.hits += 1
            return self.cache[key]
    
    def set(self, key: str, value: Any):
        with self.lock:
            if key in self.cache:
                self.cache.move_to_end(key)
            else:
                if len(self.cache) >= self.max_size:
                    # Remove oldest item
                    oldest_key = next(iter(self.cache))
                    del self.cache[oldest_key]
                    del self.timestamps[oldest_key]
            
            self.cache[key] = value
            self.timestamps[key] = datetime.now()
    
    def clear(self):
        with self.lock:
            self.cache.clear()
            self.timestamps.clear()
            self.hits = 0
            self.misses = 0
    
    def stats(self) -> Dict[str, Any]:
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': f"{hit_rate:.2f}%"
        }


class RateLimiter:
    """Token bucket rate limiter for controlling request frequency."""
    
    def __init__(self, calls: int, period: float):
        self.calls = calls
        self.period = period
        self.tokens = calls
        self.last_update = time.time()
        self.lock = threading.Lock()
    
    def _refill(self):
        now = time.time()
        elapsed = now - self.last_update
        self.tokens = min(self.calls, self.tokens + elapsed * (self.calls / self.period))
        self.last_update = now
    
    def acquire(self, blocking: bool = True) -> bool:
        with self.lock:
            self._refill()
            
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            
            if not blocking:
                return False
            
            # Wait for next token
            wait_time = (1 - self.tokens) * (self.period / self.calls)
            time.sleep(wait_time)
            self.tokens = 0
            return True


def cache_result(ttl: int = 3600, max_size: int = 128):
    """
    Decorator to cache function results with TTL and LRU eviction.
    
    Args:
        ttl: Time to live in seconds
        max_size: Maximum cache size
    """
    cache = LRUCache(max_size=max_size, ttl=ttl)
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Create cache key from function name and arguments
            key_parts = [func.__name__]
            key_parts.extend(str(arg) for arg in args)
            key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
            cache_key = ":".join(key_parts)
            
            # Try to get from cache
            result = cache.get(cache_key)
            if result is not None:
                logger.debug(f"Cache hit for {func.__name__}")
                return result
            
            # Execute function and cache result
            logger.debug(f"Cache miss for {func.__name__}")
            result = func(*args, **kwargs)
            cache.set(cache_key, result)
            return result
        
        # Expose cache stats
        wrapper.cache_stats = cache.stats
        wrapper.clear_cache = cache.clear
        
        return wrapper
    return decorator


def rate_limit(calls: int = 5, period: float = 1.0):
    """
    Decorator to rate limit function calls using token bucket algorithm.
    
    Args:
        calls: Number of calls allowed per period
        period: Time period in seconds
    """
    limiter = RateLimiter(calls=calls, period=period)
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            limiter.acquire(blocking=True)
            return func(*args, **kwargs)
        return wrapper
    return decorator


def retry(max_attempts: int = 3, backoff: float = 2.0, exceptions: tuple = (Exception,)):
    """
    Decorator to retry function on failure with exponential backoff.
    
    Args:
        max_attempts: Maximum number of retry attempts
        backoff: Backoff multiplier
        exceptions: Tuple of exceptions to catch
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 0
            while attempt < max_attempts:
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.error(f"{func.__name__} failed after {max_attempts} attempts")
                        raise
                    
                    wait_time = backoff ** attempt
                    logger.warning(
                        f"{func.__name__} failed (attempt {attempt}/{max_attempts}), "
                        f"retrying in {wait_time:.2f}s: {str(e)}"
                    )
                    time.sleep(wait_time)
            
            return None
        return wrapper
    return decorator


def monitor_performance(func: Callable) -> Callable:
    """Decorator to monitor function execution time and log performance metrics."""
    call_count = 0
    total_time = 0.0
    lock = threading.Lock()
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        nonlocal call_count, total_time
        
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            elapsed = time.time() - start_time
            
            with lock:
                call_count += 1
                total_time += elapsed
                avg_time = total_time / call_count
            
            logger.info(
                f"{func.__name__} executed in {elapsed:.4f}s "
                f"(avg: {avg_time:.4f}s, calls: {call_count})"
            )
    
    return wrapper


def log_execution(func: Callable) -> Callable:
    """Decorator to log function entry and exit with arguments."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        args_repr = [repr(a) for a in args]
        kwargs_repr = [f"{k}={v!r}" for k, v in kwargs.items()]
        signature = ", ".join(args_repr + kwargs_repr)
        
        logger.debug(f"Calling {func.__name__}({signature})")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} returned {result!r}")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} raised {type(e).__name__}: {e}")
            raise
    
    return wrapper


def validate_args(**validations):
    """
    Decorator to validate function arguments.
    
    Example:
        @validate_args(price=lambda x: x > 0, size=lambda x: x > 0)
        def create_listing(price, size):
            pass
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Get function signature
            import inspect
            sig = inspect.signature(func)
            bound_args = sig.bind(*args, **kwargs)
            bound_args.apply_defaults()
            
            # Validate each argument
            for param_name, validator in validations.items():
                if param_name in bound_args.arguments:
                    value = bound_args.arguments[param_name]
                    if not validator(value):
                        raise ValueError(
                            f"Validation failed for {param_name}={value} "
                            f"in {func.__name__}"
                        )
            
            return func(*args, **kwargs)
        return wrapper
    return decorator
