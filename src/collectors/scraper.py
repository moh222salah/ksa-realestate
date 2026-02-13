"""
Multi-threaded web scraper for real estate listings.
"""

import time
import logging
from typing import Iterator, List, Optional, Dict, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import random

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

from ..decorators import cache_result, rate_limit, retry, monitor_performance
from ..models import (
    RealEstateListing, Location, PropertyDetails, 
    PropertyType, ListingStatus
)
from ..utils.helpers import (
    extract_price, extract_area, extract_rooms, 
    generate_listing_id, normalize_neighborhood,
    parse_saudi_date, clean_text
)
from ..utils.generators import (
    batch_generator, filtered_generator, logged_generator
)

logger = logging.getLogger(__name__)


class RealEstateScraper:
    """
    Multi-threaded scraper for Saudi real estate platforms.
    
    Features:
    - Concurrent scraping with configurable thread pool
    - Automatic retries with exponential backoff
    - Rate limiting to respect server resources
    - Result caching to avoid redundant requests
    """
    
    # Sample URLs for demonstration (replace with real sources)
    PLATFORM_URLS = {
        'riyadh': 'https://example-saudi-realestate.com/riyadh',
        'jeddah': 'https://example-saudi-realestate.com/jeddah',
        'dammam': 'https://example-saudi-realestate.com/dammam',
    }
    
    def __init__(
        self,
        max_workers: int = 5,
        timeout: int = 30,
        retry_attempts: int = 3
    ):
        """
        Initialize scraper.
        
        Args:
            max_workers: Number of concurrent threads
            timeout: Request timeout in seconds
            retry_attempts: Maximum retry attempts
        """
        self.max_workers = max_workers
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.ua = UserAgent()
        self.session = self._create_session()
        
        logger.info(
            f"Scraper initialized with {max_workers} workers, "
            f"{timeout}s timeout, {retry_attempts} retries"
        )
    
    def _create_session(self) -> requests.Session:
        """Create configured requests session."""
        session = requests.Session()
        session.headers.update({
            'Accept-Language': 'ar,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml',
        })
        return session
    
    def _get_headers(self) -> Dict[str, str]:
        """Generate randomized headers."""
        return {
            'User-Agent': self.ua.random,
            'Accept-Language': 'ar,en;q=0.9',
        }
    
    @retry(max_attempts=3, backoff=2.0)
    @rate_limit(calls=5, period=1.0)
    def _fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch single page with retry and rate limiting.
        
        Args:
            url: Page URL to fetch
            
        Returns:
            HTML content or None on failure
        """
        try:
            response = self.session.get(
                url,
                headers=self._get_headers(),
                timeout=self.timeout
            )
            response.raise_for_status()
            
            # Random delay to appear more human-like
            time.sleep(random.uniform(0.5, 1.5))
            
            return response.text
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None
    
    def _parse_listing(self, html_element: Any, city: str) -> Optional[RealEstateListing]:
        """
        Parse single listing from HTML element.
        
        Args:
            html_element: BeautifulSoup element
            city: City name
            
        Returns:
            RealEstateListing or None
        """
        try:
            # Extract basic information
            title_elem = html_element.find('h3', class_='listing-title')
            if not title_elem:
                return None
            
            title = clean_text(title_elem.text)
            
            # Extract price
            price_elem = html_element.find('span', class_='price')
            price = extract_price(price_elem.text) if price_elem else None
            
            if not price:
                return None
            
            # Extract location
            location_elem = html_element.find('span', class_='location')
            neighborhood = "Unknown"
            if location_elem:
                location_text = clean_text(location_elem.text)
                neighborhood = normalize_neighborhood(location_text)
            
            location = Location(city=city, neighborhood=neighborhood)
            
            # Extract property details
            details_text = html_element.find('div', class_='details')
            details_str = details_text.text if details_text else ""
            
            area = extract_area(details_str)
            rooms = extract_rooms(details_str)
            
            details = PropertyDetails(
                area_sqm=area,
                bedrooms=rooms.get('bedrooms'),
                bathrooms=rooms.get('bathrooms')
            )
            
            # Generate unique ID
            url_elem = html_element.find('a', href=True)
            source_url = url_elem['href'] if url_elem else f"{city}/{title}"
            listing_id = generate_listing_id(source_url, title)
            
            # Extract date
            date_elem = html_element.find('span', class_='date')
            listed_date = None
            if date_elem:
                listed_date = parse_saudi_date(clean_text(date_elem.text))
            
            # Create listing
            return RealEstateListing(
                listing_id=listing_id,
                title=title,
                property_type=PropertyType.APARTMENT,  # Default, improve with better parsing
                location=location,
                price=price,
                details=details,
                source_url=source_url,
                source_platform="example_platform",
                listed_date=listed_date or datetime.now(),
                status=ListingStatus.ACTIVE
            )
            
        except Exception as e:
            logger.warning(f"Failed to parse listing: {e}")
            return None
    
    def _scrape_page(self, url: str, city: str) -> List[RealEstateListing]:
        """
        Scrape all listings from a single page.
        
        Args:
            url: Page URL
            city: City name
            
        Returns:
            List of parsed listings
        """
        html = self._fetch_page(url)
        if not html:
            return []
        
        soup = BeautifulSoup(html, 'lxml')
        listing_elements = soup.find_all('div', class_='listing-item')
        
        listings = []
        for element in listing_elements:
            listing = self._parse_listing(element, city)
            if listing:
                listings.append(listing)
        
        logger.info(f"Scraped {len(listings)} listings from {url}")
        return listings
    
    @monitor_performance
    def scrape_city(
        self,
        city: str,
        neighborhoods: Optional[List[str]] = None,
        max_pages: int = 5
    ) -> Iterator[RealEstateListing]:
        """
        Scrape listings for a city using multithreading.
        
        Args:
            city: City name (riyadh, jeddah, dammam)
            neighborhoods: Optional list of specific neighborhoods
            max_pages: Maximum number of pages to scrape
            
        Yields:
            RealEstateListing objects
        """
        city = city.lower()
        if city not in self.PLATFORM_URLS:
            logger.error(f"Unsupported city: {city}")
            return
        
        # Generate URLs to scrape
        base_url = self.PLATFORM_URLS[city]
        urls = [f"{base_url}?page={i}" for i in range(1, max_pages + 1)]
        
        logger.info(f"Starting scrape of {city} with {len(urls)} pages")
        
        # Use ThreadPoolExecutor for concurrent scraping
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_url = {
                executor.submit(self._scrape_page, url, city): url
                for url in urls
            }
            
            # Process completed tasks
            for future in as_completed(future_to_url):
                url = future_to_url[future]
                try:
                    listings = future.result()
                    
                    # Filter by neighborhood if specified
                    if neighborhoods:
                        neighborhoods_lower = [n.lower() for n in neighborhoods]
                        listings = [
                            l for l in listings
                            if l.location.neighborhood.lower() in neighborhoods_lower
                        ]
                    
                    # Yield each listing
                    for listing in listings:
                        yield listing
                        
                except Exception as e:
                    logger.error(f"Error processing {url}: {e}")
    
    def scrape_multiple_cities(
        self,
        cities: List[str],
        max_pages_per_city: int = 3
    ) -> Iterator[RealEstateListing]:
        """
        Scrape multiple cities concurrently.
        
        Args:
            cities: List of city names
            max_pages_per_city: Pages to scrape per city
            
        Yields:
            RealEstateListing objects from all cities
        """
        with ThreadPoolExecutor(max_workers=len(cities)) as executor:
            # Submit scraping task for each city
            futures = [
                executor.submit(
                    list,
                    self.scrape_city(city, max_pages=max_pages_per_city)
                )
                for city in cities
            ]
            
            # Collect and yield results
            for future in as_completed(futures):
                try:
                    listings = future.result()
                    for listing in listings:
                        yield listing
                except Exception as e:
                    logger.error(f"Error in multi-city scrape: {e}")
    
    def stream_listings(
        self,
        city: str,
        batch_size: int = 50
    ) -> Iterator[List[RealEstateListing]]:
        """
        Stream listings in batches for memory efficiency.
        
        Args:
            city: City to scrape
            batch_size: Listings per batch
            
        Yields:
            Batches of listings
        """
        listing_stream = self.scrape_city(city)
        
        # Apply generator pipeline
        logged_stream = logged_generator(
            listing_stream,
            log_every=100,
            message="Streamed {count} listings"
        )
        
        # Batch the results
        for batch in batch_generator(logged_stream, batch_size):
            yield batch


# Mock data generator for demonstration purposes
def generate_mock_listings(city: str, count: int = 100) -> List[RealEstateListing]:
    """
    Generate mock listings for testing.
    
    Args:
        city: City name
        count: Number of listings to generate
        
    Returns:
        List of mock listings
    """
    neighborhoods = {
        'riyadh': ['Al Malqa', 'Al Narjis', 'Al Olaya', 'Al Sahafa', 'King Fahd'],
        'jeddah': ['Al Zahra', 'Al Hamra', 'Al Rawdah', 'Al Salamah', 'Al Basateen'],
        'dammam': ['Al Faisaliyah', 'Al Shati', 'Al Adamah', 'Al Nada', 'Al Fursan'],
    }
    
    city_neighborhoods = neighborhoods.get(city.lower(), ['Downtown', 'Suburb'])
    property_types = list(PropertyType)
    
    listings = []
    for i in range(count):
        neighborhood = random.choice(city_neighborhoods)
        prop_type = random.choice(property_types)
        
        location = Location(city=city, neighborhood=neighborhood)
        
        # Generate realistic price ranges
        base_price = random.uniform(500000, 3000000)
        area = random.uniform(100, 400)
        
        details = PropertyDetails(
            area_sqm=area,
            bedrooms=random.randint(2, 5),
            bathrooms=random.randint(1, 4),
            parking_spaces=random.randint(1, 3),
            building_age=random.randint(0, 20)
        )
        
        listing = RealEstateListing(
            listing_id=f"{city}_{i:04d}",
            title=f"{prop_type.value.title()} in {neighborhood}",
            property_type=prop_type,
            location=location,
            price=base_price,
            details=details,
            source_platform="mock_platform",
            listed_date=datetime.now(),
            status=ListingStatus.ACTIVE
        )
        
        listings.append(listing)
    
    return listings
