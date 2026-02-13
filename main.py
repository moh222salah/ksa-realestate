"""
Main application entry point for Saudi Real Estate Analyzer.
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import List

from src.collectors.scraper import RealEstateScraper, generate_mock_listings
from src.analyzers.price_analyzer import PriceAnalyzer
from src.utils.export import DataExporter
from src.models import PropertyType

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('analyzer.log')
    ]
)

logger = logging.getLogger(__name__)


def analyze_city(
    city: str,
    max_pages: int = 5,
    use_mock_data: bool = True,
    export_formats: List[str] = None
):
    """
    Analyze real estate market for a city.
    
    Args:
        city: City name (riyadh, jeddah, dammam)
        max_pages: Maximum pages to scrape
        use_mock_data: Use mock data instead of real scraping
        export_formats: List of export formats (json, csv, sqlite)
    """
    logger.info(f"Starting analysis for {city}")
    
    # Initialize components
    scraper = RealEstateScraper(max_workers=5, timeout=30, retry_attempts=3)
    analyzer = PriceAnalyzer()
    exporter = DataExporter(output_dir='data')
    
    # Collect listings
    if use_mock_data:
        logger.info(f"Generating mock data for {city}")
        listings = generate_mock_listings(city=city, count=200)
    else:
        logger.info(f"Scraping listings from {city}")
        listings = list(scraper.scrape_city(city=city, max_pages=max_pages))
    
    if not listings:
        logger.error("No listings collected")
        return
    
    logger.info(f"Collected {len(listings)} listings")
    
    # Add to analyzer
    analyzer.add_listings(listings)
    
    # Perform analysis
    logger.info("Analyzing market trends...")
    
    # Overall statistics
    try:
        overall_stats = analyzer.analyze_by_location(city=city)
        print(f"\n{'='*60}")
        print(f"Overall Statistics for {city.title()}")
        print(f"{'='*60}")
        print(f"Total Listings: {overall_stats.count}")
        print(f"Average Price: {overall_stats.mean:,.0f} SAR")
        print(f"Median Price: {overall_stats.median:,.0f} SAR")
        print(f"Price Range: {overall_stats.min_price:,.0f} - {overall_stats.max_price:,.0f} SAR")
        print(f"Std Deviation: {overall_stats.std_dev:,.0f} SAR")
    except Exception as e:
        logger.error(f"Error in overall analysis: {e}")
    
    # Neighborhood trends
    try:
        neighborhood_trends = analyzer.analyze_trends(
            group_by='neighborhood',
            min_listings=5
        )
        
        print(f"\n{'='*60}")
        print("Top Neighborhoods by Average Price")
        print(f"{'='*60}")
        
        sorted_neighborhoods = sorted(
            neighborhood_trends.items(),
            key=lambda x: x[1].statistics.mean,
            reverse=True
        )[:10]
        
        for i, (name, trend) in enumerate(sorted_neighborhoods, 1):
            print(f"{i}. {name}")
            print(f"   Avg: {trend.statistics.mean:,.0f} SAR | "
                  f"Median: {trend.statistics.median:,.0f} SAR | "
                  f"Listings: {trend.listings_count}")
    except Exception as e:
        logger.error(f"Error in neighborhood analysis: {e}")
    
    # Property type analysis
    try:
        type_trends = analyzer.analyze_trends(
            group_by='property_type',
            min_listings=5
        )
        
        print(f"\n{'='*60}")
        print("Analysis by Property Type")
        print(f"{'='*60}")
        
        for prop_type, trend in type_trends.items():
            print(f"\n{prop_type.upper()}")
            print(f"  Listings: {trend.listings_count}")
            print(f"  Avg Price: {trend.statistics.mean:,.0f} SAR")
            print(f"  Price Range: {trend.statistics.min_price:,.0f} - "
                  f"{trend.statistics.max_price:,.0f} SAR")
    except Exception as e:
        logger.error(f"Error in property type analysis: {e}")
    
    # Outlier detection
    try:
        outliers = analyzer.detect_outliers(method='iqr')
        print(f"\n{'='*60}")
        print(f"Outlier Detection (Found {len(outliers)})")
        print(f"{'='*60}")
        
        for outlier in outliers[:5]:
            print(f"- {outlier.title}")
            print(f"  Price: {outlier.price:,.0f} SAR | Location: {outlier.location}")
    except Exception as e:
        logger.error(f"Error in outlier detection: {e}")
    
    # Market summary
    try:
        summary = analyzer.get_market_summary(city=city)
        print(f"\n{'='*60}")
        print("Market Summary")
        print(f"{'='*60}")
        print(f"Generated: {summary.get('generated_at', 'N/A')}")
        print(f"Total Listings: {summary.get('total_listings', 0)}")
        
        if 'top_neighborhoods' in summary:
            print("\nTop 5 Neighborhoods by Listing Count:")
            for hood in summary['top_neighborhoods']:
                print(f"  - {hood['name']}: {hood['count']} listings")
    except Exception as e:
        logger.error(f"Error generating market summary: {e}")
    
    # Export results
    if export_formats:
        logger.info("Exporting results...")
        
        if 'json' in export_formats:
            json_path = exporter.export_to_json(
                listings,
                f'{city}_listings_{Path.cwd()}.json'
            )
            print(f"\nExported to JSON: {json_path}")
        
        if 'csv' in export_formats:
            csv_path = exporter.export_to_csv(
                listings,
                f'{city}_listings.csv'
            )
            print(f"Exported to CSV: {csv_path}")
        
        if 'sqlite' in export_formats:
            db_path = exporter.export_to_sqlite(
                listings,
                f'{city}_real_estate.db'
            )
            print(f"Exported to SQLite: {db_path}")
        
        # Export trends
        try:
            trends_path = exporter.export_trends(
                neighborhood_trends,
                f'{city}_trends.json'
            )
            print(f"Exported trends: {trends_path}")
        except:
            pass
    
    logger.info(f"Analysis complete for {city}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Saudi Real Estate Market Analyzer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze Riyadh with mock data
  python main.py --city riyadh --mock
  
  # Analyze Jeddah and export results
  python main.py --city jeddah --export json csv sqlite
  
  # Scrape real data (requires valid sources)
  python main.py --city riyadh --pages 10
        """
    )
    
    parser.add_argument(
        '--city',
        type=str,
        required=True,
        choices=['riyadh', 'jeddah', 'dammam'],
        help='City to analyze'
    )
    
    parser.add_argument(
        '--pages',
        type=int,
        default=5,
        help='Maximum pages to scrape (default: 5)'
    )
    
    parser.add_argument(
        '--mock',
        action='store_true',
        help='Use mock data instead of real scraping'
    )
    
    parser.add_argument(
        '--export',
        nargs='+',
        choices=['json', 'csv', 'sqlite'],
        help='Export formats (can specify multiple)'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        analyze_city(
            city=args.city,
            max_pages=args.pages,
            use_mock_data=args.mock,
            export_formats=args.export
        )
    except KeyboardInterrupt:
        logger.info("Analysis interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
