"""
Generator utilities for memory-efficient data processing.
"""

from typing import Iterator, List, Any, Callable, Optional, TypeVar
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


def batch_generator(iterable: Iterator[T], batch_size: int = 100) -> Iterator[List[T]]:
    """
    Yield batches of items from an iterable.
    
    Args:
        iterable: Source iterator
        batch_size: Number of items per batch
        
    Yields:
        Lists of items up to batch_size
    """
    batch = []
    for item in iterable:
        batch.append(item)
        if len(batch) >= batch_size:
            yield batch
            batch = []
    
    # Yield remaining items
    if batch:
        yield batch


def filtered_generator(
    iterable: Iterator[T],
    predicate: Callable[[T], bool]
) -> Iterator[T]:
    """
    Lazily filter items from an iterable.
    
    Args:
        iterable: Source iterator
        predicate: Filter function returning True to keep item
        
    Yields:
        Items that pass the filter
    """
    for item in iterable:
        if predicate(item):
            yield item


def transform_generator(
    iterable: Iterator[T],
    transform: Callable[[T], Any]
) -> Iterator[Any]:
    """
    Lazily transform items from an iterable.
    
    Args:
        iterable: Source iterator
        transform: Transformation function
        
    Yields:
        Transformed items
    """
    for item in iterable:
        try:
            yield transform(item)
        except Exception as e:
            logger.warning(f"Transform failed for item: {e}")
            continue


def chain_generators(*iterables: Iterator[T]) -> Iterator[T]:
    """
    Chain multiple iterators into a single stream.
    
    Args:
        *iterables: Variable number of iterators
        
    Yields:
        Items from all iterators in sequence
    """
    for iterable in iterables:
        yield from iterable


def deduplicate_generator(
    iterable: Iterator[T],
    key: Optional[Callable[[T], Any]] = None
) -> Iterator[T]:
    """
    Remove duplicate items from stream.
    
    Args:
        iterable: Source iterator
        key: Optional function to extract comparison key
        
    Yields:
        Unique items based on key
    """
    seen = set()
    for item in iterable:
        item_key = key(item) if key else item
        if item_key not in seen:
            seen.add(item_key)
            yield item


def paginated_generator(
    fetch_page: Callable[[int], List[T]],
    start_page: int = 1,
    max_pages: Optional[int] = None
) -> Iterator[T]:
    """
    Generate items from paginated API responses.
    
    Args:
        fetch_page: Function that fetches a page by number
        start_page: Starting page number
        max_pages: Maximum number of pages to fetch
        
    Yields:
        Individual items from all pages
    """
    page = start_page
    pages_fetched = 0
    
    while True:
        if max_pages and pages_fetched >= max_pages:
            break
        
        try:
            items = fetch_page(page)
            if not items:
                break
            
            for item in items:
                yield item
            
            page += 1
            pages_fetched += 1
            
        except Exception as e:
            logger.error(f"Error fetching page {page}: {e}")
            break


def sliding_window_generator(
    iterable: Iterator[T],
    window_size: int
) -> Iterator[List[T]]:
    """
    Generate sliding windows over an iterable.
    
    Args:
        iterable: Source iterator
        window_size: Size of each window
        
    Yields:
        Lists representing sliding windows
    """
    window = []
    
    for item in iterable:
        window.append(item)
        if len(window) > window_size:
            window.pop(0)
        
        if len(window) == window_size:
            yield window.copy()


def throttled_generator(
    iterable: Iterator[T],
    rate_limiter: Any
) -> Iterator[T]:
    """
    Throttle items based on rate limiter.
    
    Args:
        iterable: Source iterator
        rate_limiter: Rate limiter with acquire() method
        
    Yields:
        Items at throttled rate
    """
    for item in iterable:
        rate_limiter.acquire()
        yield item


def logged_generator(
    iterable: Iterator[T],
    log_every: int = 100,
    message: str = "Processed {count} items"
) -> Iterator[T]:
    """
    Log progress while streaming items.
    
    Args:
        iterable: Source iterator
        log_every: Log frequency
        message: Log message template with {count} placeholder
        
    Yields:
        Items with periodic logging
    """
    count = 0
    for item in iterable:
        count += 1
        if count % log_every == 0:
            logger.info(message.format(count=count))
        yield item


def parallel_generator(
    iterables: List[Iterator[T]],
    max_items: Optional[int] = None
) -> Iterator[T]:
    """
    Interleave items from multiple iterators.
    
    Args:
        iterables: List of iterators to merge
        max_items: Maximum total items to yield
        
    Yields:
        Items from all iterators in round-robin fashion
    """
    active_iterators = list(iterables)
    items_yielded = 0
    
    while active_iterators:
        if max_items and items_yielded >= max_items:
            break
        
        for iterator in active_iterators[:]:
            try:
                item = next(iterator)
                yield item
                items_yielded += 1
                
                if max_items and items_yielded >= max_items:
                    break
                    
            except StopIteration:
                active_iterators.remove(iterator)


def accumulate_generator(
    iterable: Iterator[T],
    accumulator: Callable[[Any, T], Any],
    initial: Any = None
) -> Iterator[Any]:
    """
    Generate accumulated values.
    
    Args:
        iterable: Source iterator
        accumulator: Function to accumulate (acc, item) -> new_acc
        initial: Initial accumulator value
        
    Yields:
        Accumulated values at each step
    """
    acc = initial
    for item in iterable:
        acc = accumulator(acc, item)
        yield acc


def peek_generator(iterable: Iterator[T]) -> tuple[Optional[T], Iterator[T]]:
    """
    Peek at the first item without consuming the iterator.
    
    Args:
        iterable: Source iterator
        
    Returns:
        Tuple of (first_item, full_iterator)
    """
    try:
        first_item = next(iterable)
        
        def new_iterator():
            yield first_item
            yield from iterable
        
        return first_item, new_iterator()
    except StopIteration:
        return None, iter([])
