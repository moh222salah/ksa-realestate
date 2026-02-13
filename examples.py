"""
Example usage scripts for Saudi Real Estate Analyzer.

This file demonstrates various use cases and features of the analyzer.
"""

import logging
from src.collectors.scraper import RealEstateScraper, generate_mock_listings
from src.analyzers.price_analyzer import PriceAnalyzer
from src.utils.export import DataExporter
from src.utils.generators import batch_generator, filtered_generator
from src.models import PropertyType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_basic_analysis():
    """Example 1: Basic market analysis for a city."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Market Analysis")
    print("="*60)
    
    # Generate mock data
    listings = generate_mock_listings('riyadh', count=100)
    
    # Initialize analyzer
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    # Get statistics
    stats = analyzer.analyze_by_location(city='riyadh')
    
    print(f"\nTotal Listings: {stats.count}")
    print(f"Average Price: {stats.mean:,.0f} SAR")
    print(f"Median Price: {stats.median:,.0f} SAR")
    print(f"Price Range: {stats.min_price:,.0f} - {stats.max_price:,.0f} SAR")


def example_neighborhood_comparison():
    """Example 2: Compare neighborhoods."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Neighborhood Comparison")
    print("="*60)
    
    listings = generate_mock_listings('riyadh', count=200)
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    # Get top 3 neighborhoods
    trends = analyzer.analyze_trends(group_by='neighborhood', min_listings=10)
    sorted_neighborhoods = sorted(
        trends.items(),
        key=lambda x: x[1].statistics.mean,
        reverse=True
    )[:3]
    
    print("\nTop 3 Most Expensive Neighborhoods:")
    for i, (name, trend) in enumerate(sorted_neighborhoods, 1):
        print(f"\n{i}. {name}")
        print(f"   Average Price: {trend.statistics.mean:,.0f} SAR")
        print(f"   Median Price: {trend.statistics.median:,.0f} SAR")
        print(f"   Total Listings: {trend.listings_count}")


def example_property_type_analysis():
    """Example 3: Analyze by property type."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Property Type Analysis")
    print("="*60)
    
    listings = generate_mock_listings('jeddah', count=150)
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    trends = analyzer.analyze_trends(group_by='property_type', min_listings=5)
    
    print("\nPrice Analysis by Property Type:")
    for prop_type, trend in trends.items():
        print(f"\n{prop_type.upper()}")
        print(f"  Listings: {trend.listings_count}")
        print(f"  Avg: {trend.statistics.mean:,.0f} SAR")
        print(f"  Min: {trend.statistics.min_price:,.0f} SAR")
        print(f"  Max: {trend.statistics.max_price:,.0f} SAR")


def example_concurrent_scraping():
    """Example 4: Multi-threaded scraping."""
    print("\n" + "="*60)
    print("EXAMPLE 4: Concurrent Scraping Demo")
    print("="*60)
    
    scraper = RealEstateScraper(max_workers=3)
    
    print("\nScraping multiple cities concurrently...")
    cities = ['riyadh', 'jeddah', 'dammam']
    
    # In real usage, this would scrape actual websites
    # For demo, we'll use mock data
    all_listings = []
    for city in cities:
        listings = generate_mock_listings(city, count=30)
        all_listings.extend(listings)
        print(f"  Collected {len(listings)} listings from {city.title()}")
    
    print(f"\nTotal listings collected: {len(all_listings)}")


def example_streaming_pipeline():
    """Example 5: Memory-efficient streaming with generators."""
    print("\n" + "="*60)
    print("EXAMPLE 5: Streaming Data Pipeline")
    print("="*60)
    
    # Generate large dataset
    all_listings = generate_mock_listings('riyadh', count=500)
    
    print(f"\nProcessing {len(all_listings)} listings with generators...")
    
    # Create streaming pipeline
    listing_stream = iter(all_listings)
    
    # Filter: only apartments over 500k
    filtered = filtered_generator(
        listing_stream,
        lambda l: l.property_type == PropertyType.APARTMENT and l.price > 500000
    )
    
    # Process in batches
    batch_count = 0
    total_processed = 0
    
    for batch in batch_generator(filtered, batch_size=50):
        batch_count += 1
        total_processed += len(batch)
        print(f"  Processed batch {batch_count}: {len(batch)} listings")
    
    print(f"\nTotal processed: {total_processed} listings in {batch_count} batches")


def example_outlier_detection():
    """Example 6: Detect price outliers."""
    print("\n" + "="*60)
    print("EXAMPLE 6: Outlier Detection")
    print("="*60)
    
    listings = generate_mock_listings('dammam', count=100)
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    outliers = analyzer.detect_outliers(method='iqr')
    
    print(f"\nFound {len(outliers)} price outliers:")
    for outlier in outliers[:5]:
        print(f"  - {outlier.title}")
        print(f"    Price: {outlier.price:,.0f} SAR")
        print(f"    Location: {outlier.location.neighborhood}")


def example_export_results():
    """Example 7: Export analysis results."""
    print("\n" + "="*60)
    print("EXAMPLE 7: Export Results")
    print("="*60)
    
    listings = generate_mock_listings('riyadh', count=50)
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    exporter = DataExporter(output_dir='data/examples')
    
    # Export to different formats
    print("\nExporting data...")
    
    json_path = exporter.export_to_json(listings, 'sample_listings.json')
    print(f"  JSON: {json_path}")
    
    csv_path = exporter.export_to_csv(listings, 'sample_listings.csv')
    print(f"  CSV: {csv_path}")
    
    db_path = exporter.export_to_sqlite(listings, 'sample_listings.db')
    print(f"  SQLite: {db_path}")
    
    # Export trends
    trends = analyzer.analyze_trends(group_by='neighborhood', min_listings=3)
    trends_path = exporter.export_trends(trends, 'sample_trends.json')
    print(f"  Trends: {trends_path}")


def example_market_summary():
    """Example 8: Generate comprehensive market summary."""
    print("\n" + "="*60)
    print("EXAMPLE 8: Market Summary Report")
    print("="*60)
    
    listings = generate_mock_listings('riyadh', count=200)
    analyzer = PriceAnalyzer()
    analyzer.add_listings(listings)
    
    summary = analyzer.get_market_summary(city='riyadh')
    
    print(f"\nMarket Summary for Riyadh")
    print(f"Total Listings: {summary['total_listings']}")
    
    print("\nOverall Statistics:")
    stats = summary['overall_statistics']
    print(f"  Average: {stats['mean']:,.0f} SAR")
    print(f"  Median: {stats['median']:,.0f} SAR")
    print(f"  Range: {stats['min']:,.0f} - {stats['max']:,.0f} SAR")
    
    print("\nTop Neighborhoods:")
    for hood in summary['top_neighborhoods'][:5]:
        print(f"  {hood['name']}: {hood['count']} listings")


def example_custom_filtering():
    """Example 9: Custom filtering and analysis."""
    print("\n" + "="*60)
    print("EXAMPLE 9: Custom Filtering")
    print("="*60)
    
    listings = generate_mock_listings('jeddah', count=150)
    
    # Filter: Villas with 4+ bedrooms, price under 2M
    filtered = [
        l for l in listings
        if l.property_type == PropertyType.VILLA
        and l.details
        and l.details.bedrooms
        and l.details.bedrooms >= 4
        and l.price < 2000000
    ]
    
    print(f"\nFound {len(filtered)} villas matching criteria")
    
    if filtered:
        analyzer = PriceAnalyzer()
        analyzer.add_listings(filtered)
        stats = analyzer.analyze_by_location(city='jeddah')
        
        print(f"Average Price: {stats.mean:,.0f} SAR")
        print(f"Price Range: {stats.min_price:,.0f} - {stats.max_price:,.0f} SAR")


def run_all_examples():
    """Run all examples."""
    examples = [
        example_basic_analysis,
        example_neighborhood_comparison,
        example_property_type_analysis,
        example_concurrent_scraping,
        example_streaming_pipeline,
        example_outlier_detection,
        example_export_results,
        example_market_summary,
        example_custom_filtering,
    ]
    
    for example in examples:
        try:
            example()
        except Exception as e:
            logger.error(f"Error in {example.__name__}: {e}")
        
        print()  # Blank line between examples


if __name__ == '__main__':
    print("\n" + "="*60)
    print("SAUDI REAL ESTATE ANALYZER - USAGE EXAMPLES")
    print("="*60)
    
    run_all_examples()
    
    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)
