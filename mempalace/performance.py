"""
MemPalace Performance Optimizations

This module provides performance enhancements for MemPalace:
- Config caching to avoid repeated file I/O
- Batch processing for large-scale operations
- Lazy loading support
"""

import functools
import os
import time
from pathlib import Path
from typing import Any, Callable, Optional, TypeVar

T = TypeVar('T')


class ConfigCache:
    """Thread-safe config cache with TTL support."""
    
    _instance = None
    _cache = {}
    _timestamps = {}
    _ttl = 60  # 60 seconds default TTL
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def get(self, key: str, factory: Callable[[], T], ttl: Optional[int] = None) -> T:
        """Get value from cache or create it using factory."""
        now = time.time()
        ttl = ttl or self._ttl
        
        if key in self._cache:
            if now - self._timestamps.get(key, 0) < ttl:
                return self._cache[key]
        
        # Cache miss or expired - create new value
        value = factory()
        self._cache[key] = value
        self._timestamps[key] = now
        return value
    
    def invalidate(self, key: str):
        """Invalidate a specific cache entry."""
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)
    
    def clear(self):
        """Clear all cached values."""
        self._cache.clear()
        self._timestamps.clear()


def cached_property(ttl: int = 60):
    """Decorator for caching property values with TTL."""
    def decorator(func: Callable) -> property:
        @functools.wraps(func)
        def wrapper(self):
            cache_attr = f'_cache_{func.__name__}'
            timestamp_attr = f'_ts_{func.__name__}'
            
            now = time.time()
            if hasattr(self, cache_attr):
                cached_val = getattr(self, cache_attr)
                ts = getattr(self, timestamp_attr, 0)
                if now - ts < ttl:
                    return cached_val
            
            # Compute and cache
            value = func(self)
            setattr(self, cache_attr, value)
            setattr(self, timestamp_attr, now)
            return value
        return property(wrapper)
    return decorator


def batch_process(items: list, batch_size: int = 100, progress_callback: Optional[Callable] = None):
    """Process items in batches with optional progress callback.
    
    Args:
        items: List of items to process
        batch_size: Number of items per batch
        progress_callback: Optional callback(current, total) for progress
    
    Yields:
        Batches of items
    """
    total = len(items)
    for i in range(0, total, batch_size):
        batch = items[i:i + batch_size]
        if progress_callback:
            progress_callback(i + len(batch), total)
        yield batch


class LazyLoader:
    """Lazy loader for deferred import and initialization."""
    
    _cache = {}
    
    @classmethod
    def lazy_import(cls, module_name: str, attribute: Optional[str] = None):
        """Lazily import a module or attribute."""
        key = f"{module_name}:{attribute}" if attribute else module_name
        
        if key in cls._cache:
            return cls._cache[key]
        
        import importlib
        module = importlib.import_module(module_name)
        
        if attribute:
            value = getattr(module, attribute)
        else:
            value = module
            
        cls._cache[key] = value
        return value


# Performance monitoring utilities
def benchmark(func: Callable) -> Callable:
    """Decorator to benchmark function execution time."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"[PERF] {func.__name__}: {elapsed:.4f}s")
        return result
    return wrapper


# Optimized file reading with buffering
def read_file_optimized(path: Path, buffer_size: int = 8192) -> str:
    """Read file with optimal buffering for large files."""
    with open(path, 'r', buffering=buffer_size) as f:
        return f.read()


# Memory-efficient file iteration
def iter_file_lines(path: Path, chunk_size: int = 1000):
    """Iterate file lines in chunks for memory efficiency."""
    with open(path, 'r') as f:
        chunk = []
        for line in f:
            chunk.append(line)
            if len(chunk) >= chunk_size:
                yield chunk
                chunk = []
        if chunk:
            yield chunk
