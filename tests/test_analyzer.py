"""
Comprehensive test suite for Saudi Real Estate Analyzer.
"""

import pytest
from datetime import datetime, timedelta

from src.decorators import (
    LRUCache, RateLimiter, cache_result, rate_limit,
    retry, monitor_performance
)
from src.models import (
    RealEstateListing, Location, PropertyDetails,
    PropertyType, ListingStatus, PriceStatistics
)
from src.utils.helpers import (
    extract_price, extract_area, extract_rooms,
    generate_listing_id, normalize_neighborhood
)
from src.utils.generators import (
    batch_generator, filtered_generator, deduplicate_generator
)
from src.analyzers.price_analyzer import PriceAnalyzer
from src.collectors.scraper import generate_mock_listings


class TestDecorators:
    """Test decorator functionality."""
    
    def test_lru_cache_basic(self):
        """Test basic LRU cache operations."""
        cache = LRUCache(max_size=3, ttl=3600)
        
        cache.set('key1', 'value1')
        assert cache.get('key1') == 'value1'
        assert cache.hits == 1
        
        assert cache.get('nonexistent') is None
        assert cache.misses == 1
    
    def test_lru_cache_eviction(self):
        """Test LRU eviction policy."""
        cache = LRUCache(max_size=2, ttl=3600)
        
        cache.set('key1', 'value1')
        cache.set('key2', 'value2')
        cache.set('key3', 'value3')  # Should evict key1
        
        assert cache.get('key1') is None
        assert cache.get('key2') == 'value2'
        assert cache.get('key3') == 'value3'
    
    def test_rate_limiter(self):
        """Test rate limiting."""
        import time
        limiter = RateLimiter(calls=2, period=1.0)
        
        start = time.time()
        limiter.acquire()
        limiter.acquire()
        limiter.acquire()  # Should block
        elapsed = time.time() - start
        
        assert elapsed >= 0.5  # At least half second delay
    
    def test_cache_decorator(self):
        """Test cache decorator."""
        call_count = 0
        
        @cache_result(ttl=3600, max_size=10)
        def expensive_function(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        result1 = expensive_function(5)
        result2 = expensive_function(5)  # Should use cache
        
        assert result1 == 10
        assert result2 == 10
        assert call_count == 1  # Only called once
    
    def test_retry_decorator(self):
        """Test retry decorator."""
        attempt_count = 0
        
        @retry(max_attempts=3, backoff=0.1)
        def failing_function():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                raise ValueError("Not yet")
            return "success"
        
        result = failing_function()
        assert result == "success"
        assert attempt_count == 3


class TestModels:
    """Test data models."""
    
    def test_location_creation(self):
        """Test location model."""
        location = Location(
            city="Riyadh",
            neighborhood="Al Malqa",
            district="North"
        )
        
        assert location.city == "Riyadh"
        assert "Al Malqa" in str(location)
    
    def test_property_details(self):
        """Test property details model."""
        details = PropertyDetails(
            bedrooms=3,
            bathrooms=2,
            area_sqm=150.5
        )
        
        assert details.total_rooms == 5
        assert details.bedrooms == 3
    
    def test_listing_creation(self):
        """Test listing model."""
        location = Location(city="Riyadh", neighborhood="Al Olaya")
        details = PropertyDetails(bedrooms=2, bathrooms=1, area_sqm=100)
        
        listing = RealEstateListing(
            listing_id="test_001",
            title="Modern Apartment",
            property_type=PropertyType.APARTMENT,
            location=location,
            price=500000,
            details=details
        )
        
        assert listing.price_per_sqm == 5000
        assert listing.listing_id == "test_001"
    
    def test_listing_to_dict(self):
        """Test listing serialization."""
        location = Location(city="Riyadh", neighborhood="Al Malqa")
        listing = RealEstateListing(
            listing_id="test_001",
            title="Test Listing",
            property_type=PropertyType.VILLA,
            location=location,
            price=1000000
        )
        
        data = listing.to_dict()
        assert data['listing_id'] == "test_001"
        assert data['city'] == "Riyadh"
        assert data['price'] == 1000000
    
    def test_price_statistics(self):
        """Test price statistics model."""
        stats = PriceStatistics(
            mean=500000,
            median=450000,
            min_price=300000,
            max_price=800000,
            std_dev=150000,
            count=100,
            percentile_25=400000,
            percentile_75=600000
        )
        
        assert stats.iqr == 200000
        assert stats.count == 100


class TestHelpers:
    """Test utility helpers."""
    
    def test_extract_price_english(self):
        """Test price extraction from English text."""
        text = "Price: 500,000 SAR"
        price = extract_price(text)
        assert price == 500000
    
    def test_extract_price_arabic(self):
        """Test price extraction from Arabic text."""
        text = "السعر: ٥٠٠٬٠٠٠ ريال"
        price = extract_price(text)
        assert price == 500000
    
    def test_extract_area(self):
        """Test area extraction."""
        text = "Area: 150 sqm"
        area = extract_area(text)
        assert area == 150
    
    def test_extract_rooms(self):
        """Test room extraction."""
        text = "3 bedrooms, 2 bathrooms"
        rooms = extract_rooms(text)
        assert rooms['bedrooms'] == 3
        assert rooms['bathrooms'] == 2
    
    def test_generate_listing_id(self):
        """Test listing ID generation."""
        id1 = generate_listing_id("http://example.com/1", "Test Listing")
        id2 = generate_listing_id("http://example.com/1", "Test Listing")
        id3 = generate_listing_id("http://example.com/2", "Test Listing")
        
        assert id1 == id2  # Same input = same ID
        assert id1 != id3  # Different input = different ID
        assert len(id1) == 16
    
    def test_normalize_neighborhood(self):
        """Test neighborhood normalization."""
        assert normalize_neighborhood("حي Al Malqa") == "Malqa"
        assert normalize_neighborhood("  Al Narjis  ") == "Narjis"


class TestGenerators:
    """Test generator utilities."""
    
    def test_batch_generator(self):
        """Test batching."""
        items = range(10)
        batches = list(batch_generator(iter(items), batch_size=3))
        
        assert len(batches) == 4
        assert batches[0] == [0, 1, 2]
        assert batches[-1] == [9]
    
    def test_filtered_generator(self):
        """Test filtering."""
        items = range(10)
        filtered = list(filtered_generator(
            iter(items),
            lambda x: x % 2 == 0
        ))
        
        assert filtered == [0, 2, 4, 6, 8]
    
    def test_deduplicate_generator(self):
        """Test deduplication."""
        items = [1, 2, 2, 3, 3, 3, 4]
        unique = list(deduplicate_generator(iter(items)))
        
        assert unique == [1, 2, 3, 4]


class TestPriceAnalyzer:
    """Test price analysis functionality."""
    
    @pytest.fixture
    def analyzer_with_data(self):
        """Create analyzer with mock data."""
        analyzer = PriceAnalyzer()
        listings = generate_mock_listings('riyadh', count=50)
        analyzer.add_listings(listings)
        return analyzer
    
    def test_calculate_statistics(self):
        """Test statistics calculation."""
        prices = [100000, 200000, 300000, 400000, 500000]
        stats = PriceAnalyzer.calculate_statistics(prices)
        
        assert stats.mean == 300000
        assert stats.median == 300000
        assert stats.count == 5
    
    def test_analyze_by_location(self, analyzer_with_data):
        """Test location-based analysis."""
        stats = analyzer_with_data.analyze_by_location(city='riyadh')
        
        assert stats.count > 0
        assert stats.mean > 0
        assert stats.min_price < stats.max_price
    
    def test_analyze_trends(self, analyzer_with_data):
        """Test trend analysis."""
        trends = analyzer_with_data.analyze_trends(
            group_by='neighborhood',
            min_listings=2
        )
        
        assert len(trends) > 0
        for name, trend in trends.items():
            assert trend.listings_count >= 2
            assert trend.statistics.mean > 0
    
    def test_detect_outliers(self, analyzer_with_data):
        """Test outlier detection."""
        outliers = analyzer_with_data.detect_outliers(method='iqr')
        
        # Should be some outliers in mock data
        assert isinstance(outliers, list)
    
    def test_get_market_summary(self, analyzer_with_data):
        """Test market summary generation."""
        summary = analyzer_with_data.get_market_summary(city='riyadh')
        
        assert 'total_listings' in summary
        assert 'overall_statistics' in summary
        assert summary['total_listings'] > 0


class TestScraper:
    """Test scraping functionality."""
    
    def test_generate_mock_listings(self):
        """Test mock listing generation."""
        listings = generate_mock_listings('riyadh', count=10)
        
        assert len(listings) == 10
        assert all(isinstance(l, RealEstateListing) for l in listings)
        assert all(l.location.city == 'riyadh' for l in listings)
    
    def test_mock_listings_variety(self):
        """Test variety in mock data."""
        listings = generate_mock_listings('riyadh', count=50)
        
        # Should have multiple neighborhoods
        neighborhoods = set(l.location.neighborhood for l in listings)
        assert len(neighborhoods) > 1
        
        # Should have multiple property types
        prop_types = set(l.property_type for l in listings)
        assert len(prop_types) > 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
