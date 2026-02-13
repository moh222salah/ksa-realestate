"""
Price analysis and market trend calculation.
"""

import logging
from typing import List, Dict, Any, Optional
from collections import defaultdict
from datetime import datetime, timedelta
import statistics

import numpy as np

from ..models import (
    RealEstateListing, PriceStatistics, MarketTrend,
    PropertyType
)
from ..decorators import monitor_performance, cache_result

logger = logging.getLogger(__name__)


class PriceAnalyzer:
    """
    Analyzes real estate prices and calculates market trends.
    
    Features:
    - Statistical analysis by location, property type, and time
    - Price trend detection
    - Market segment comparison
    - Outlier detection
    """
    
    def __init__(self):
        """Initialize analyzer."""
        self.listings: List[RealEstateListing] = []
        logger.info("PriceAnalyzer initialized")
    
    def add_listings(self, listings: List[RealEstateListing]):
        """
        Add listings to analyzer.
        
        Args:
            listings: List of listings to analyze
        """
        self.listings.extend(listings)
        logger.info(f"Added {len(listings)} listings, total: {len(self.listings)}")
    
    def clear_listings(self):
        """Clear all stored listings."""
        self.listings.clear()
        logger.info("Cleared all listings")
    
    @staticmethod
    def calculate_statistics(prices: List[float]) -> PriceStatistics:
        """
        Calculate statistical summary of prices.
        
        Args:
            prices: List of price values
            
        Returns:
            PriceStatistics object
        """
        if not prices:
            raise ValueError("Cannot calculate statistics for empty price list")
        
        prices_array = np.array(prices)
        
        return PriceStatistics(
            mean=float(np.mean(prices_array)),
            median=float(np.median(prices_array)),
            min_price=float(np.min(prices_array)),
            max_price=float(np.max(prices_array)),
            std_dev=float(np.std(prices_array)),
            count=len(prices),
            percentile_25=float(np.percentile(prices_array, 25)),
            percentile_75=float(np.percentile(prices_array, 75))
        )
    
    def _group_listings(
        self,
        listings: List[RealEstateListing],
        group_by: str
    ) -> Dict[str, List[RealEstateListing]]:
        """
        Group listings by specified attribute.
        
        Args:
            listings: Listings to group
            group_by: Attribute name (neighborhood, property_type, city)
            
        Returns:
            Dictionary mapping group keys to listing lists
        """
        groups = defaultdict(list)
        
        for listing in listings:
            if group_by == 'neighborhood':
                key = listing.location.neighborhood
            elif group_by == 'city':
                key = listing.location.city
            elif group_by == 'property_type':
                key = listing.property_type.value
            else:
                key = 'all'
            
            groups[key].append(listing)
        
        return dict(groups)
    
    @monitor_performance
    def analyze_by_location(
        self,
        city: Optional[str] = None,
        neighborhood: Optional[str] = None
    ) -> PriceStatistics:
        """
        Analyze prices for specific location.
        
        Args:
            city: Filter by city
            neighborhood: Filter by neighborhood
            
        Returns:
            Price statistics for location
        """
        filtered = self.listings
        
        if city:
            filtered = [l for l in filtered if l.location.city.lower() == city.lower()]
        
        if neighborhood:
            filtered = [
                l for l in filtered
                if l.location.neighborhood.lower() == neighborhood.lower()
            ]
        
        if not filtered:
            raise ValueError(f"No listings found for location")
        
        prices = [l.price for l in filtered]
        stats = self.calculate_statistics(prices)
        
        logger.info(
            f"Location analysis: {len(filtered)} listings, "
            f"avg price: {stats.mean:,.0f} SAR"
        )
        
        return stats
    
    @monitor_performance
    def analyze_trends(
        self,
        listings: Optional[List[RealEstateListing]] = None,
        group_by: str = 'neighborhood',
        min_listings: int = 5
    ) -> Dict[str, MarketTrend]:
        """
        Analyze market trends grouped by specified attribute.
        
        Args:
            listings: Listings to analyze (uses stored if None)
            group_by: Group by attribute (neighborhood, city, property_type)
            min_listings: Minimum listings required per group
            
        Returns:
            Dictionary mapping group names to market trends
        """
        if listings is None:
            listings = self.listings
        
        if not listings:
            raise ValueError("No listings to analyze")
        
        groups = self._group_listings(listings, group_by)
        trends = {}
        
        for group_name, group_listings in groups.items():
            if len(group_listings) < min_listings:
                logger.debug(
                    f"Skipping {group_name}: only {len(group_listings)} listings"
                )
                continue
            
            # Calculate statistics
            prices = [l.price for l in group_listings]
            stats = self.calculate_statistics(prices)
            
            # Calculate average days on market
            days_on_market = [
                l.age_days for l in group_listings
                if l.age_days is not None
            ]
            avg_days = statistics.mean(days_on_market) if days_on_market else None
            
            # Determine property type for group
            if group_by == 'property_type':
                prop_type = PropertyType(group_name)
            else:
                # Use most common property type in group
                type_counts = defaultdict(int)
                for l in group_listings:
                    type_counts[l.property_type] += 1
                prop_type = max(type_counts.items(), key=lambda x: x[1])[0]
            
            trend = MarketTrend(
                location=group_name,
                property_type=prop_type,
                time_period="current",
                statistics=stats,
                listings_count=len(group_listings),
                avg_days_on_market=avg_days
            )
            
            trends[group_name] = trend
        
        logger.info(f"Analyzed trends for {len(trends)} groups")
        return trends
    
    def compare_neighborhoods(
        self,
        city: str,
        neighborhoods: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Compare multiple neighborhoods in a city.
        
        Args:
            city: City name
            neighborhoods: List of neighborhood names
            
        Returns:
            Comparison data for each neighborhood
        """
        comparison = {}
        
        for neighborhood in neighborhoods:
            try:
                stats = self.analyze_by_location(city=city, neighborhood=neighborhood)
                
                # Get listings for this neighborhood
                neighborhood_listings = [
                    l for l in self.listings
                    if l.location.city.lower() == city.lower()
                    and l.location.neighborhood.lower() == neighborhood.lower()
                ]
                
                # Calculate price per sqm statistics
                prices_per_sqm = [
                    l.price_per_sqm for l in neighborhood_listings
                    if l.price_per_sqm is not None
                ]
                
                comparison[neighborhood] = {
                    'statistics': stats.to_dict(),
                    'avg_price_per_sqm': statistics.mean(prices_per_sqm) if prices_per_sqm else None,
                    'listings_count': len(neighborhood_listings)
                }
                
            except ValueError as e:
                logger.warning(f"Could not analyze {neighborhood}: {e}")
                continue
        
        return comparison
    
    def detect_outliers(
        self,
        listings: Optional[List[RealEstateListing]] = None,
        method: str = 'iqr'
    ) -> List[RealEstateListing]:
        """
        Detect price outliers.
        
        Args:
            listings: Listings to check (uses stored if None)
            method: Detection method ('iqr' or 'zscore')
            
        Returns:
            List of outlier listings
        """
        if listings is None:
            listings = self.listings
        
        if not listings:
            return []
        
        prices = np.array([l.price for l in listings])
        outliers = []
        
        if method == 'iqr':
            q1 = np.percentile(prices, 25)
            q3 = np.percentile(prices, 75)
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            outliers = [
                l for l in listings
                if l.price < lower_bound or l.price > upper_bound
            ]
            
        elif method == 'zscore':
            mean = np.mean(prices)
            std = np.std(prices)
            
            outliers = [
                l for l in listings
                if abs((l.price - mean) / std) > 3
            ]
        
        logger.info(f"Found {len(outliers)} outliers using {method} method")
        return outliers
    
    def price_distribution(
        self,
        listings: Optional[List[RealEstateListing]] = None,
        bins: int = 10
    ) -> Dict[str, Any]:
        """
        Calculate price distribution histogram.
        
        Args:
            listings: Listings to analyze
            bins: Number of histogram bins
            
        Returns:
            Distribution data
        """
        if listings is None:
            listings = self.listings
        
        prices = [l.price for l in listings]
        
        counts, bin_edges = np.histogram(prices, bins=bins)
        
        return {
            'bins': [f"{int(bin_edges[i]):,} - {int(bin_edges[i+1]):,}" for i in range(len(bin_edges)-1)],
            'counts': counts.tolist(),
            'total': len(prices)
        }
    
    @cache_result(ttl=1800)
    def get_market_summary(self, city: Optional[str] = None) -> Dict[str, Any]:
        """
        Get comprehensive market summary.
        
        Args:
            city: Optional city filter
            
        Returns:
            Market summary statistics
        """
        listings = self.listings
        if city:
            listings = [l for l in listings if l.location.city.lower() == city.lower()]
        
        if not listings:
            return {'error': 'No listings available'}
        
        # Overall statistics
        prices = [l.price for l in listings]
        overall_stats = self.calculate_statistics(prices)
        
        # By property type
        by_type = self._group_listings(listings, 'property_type')
        type_stats = {}
        for prop_type, type_listings in by_type.items():
            type_prices = [l.price for l in type_listings]
            if type_prices:
                type_stats[prop_type] = {
                    'count': len(type_listings),
                    'avg_price': statistics.mean(type_prices),
                    'median_price': statistics.median(type_prices)
                }
        
        # Top neighborhoods by listing count
        by_neighborhood = self._group_listings(listings, 'neighborhood')
        top_neighborhoods = sorted(
            by_neighborhood.items(),
            key=lambda x: len(x[1]),
            reverse=True
        )[:5]
        
        return {
            'total_listings': len(listings),
            'overall_statistics': overall_stats.to_dict(),
            'by_property_type': type_stats,
            'top_neighborhoods': [
                {'name': name, 'count': len(listings)}
                for name, listings in top_neighborhoods
            ],
            'generated_at': datetime.now().isoformat()
        }
