"""
Saudi Real Estate Analyzer

A high-performance real estate price analysis engine for the Saudi Arabian market.
"""

__version__ = '1.0.0'
__author__ = 'Your Name'
__license__ = 'MIT'

from src.collectors.scraper import RealEstateScraper, generate_mock_listings
from src.analyzers.price_analyzer import PriceAnalyzer
from src.models import (
    RealEstateListing,
    Location,
    PropertyDetails,
    PropertyType,
    ListingStatus,
    PriceStatistics,
    MarketTrend,
)
from src.utils.export import DataExporter

__all__ = [
    'RealEstateScraper',
    'PriceAnalyzer',
    'DataExporter',
    'RealEstateListing',
    'Location',
    'PropertyDetails',
    'PropertyType',
    'ListingStatus',
    'PriceStatistics',
    'MarketTrend',
    'generate_mock_listings',
]
