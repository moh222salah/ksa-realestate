"""
Utility helper functions.
"""

import re
import hashlib
from typing import Optional, Dict, Any, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def extract_price(text: str) -> Optional[float]:
    """
    Extract price from Arabic or English text.
    
    Args:
        text: Text containing price information
        
    Returns:
        Extracted price as float or None
    """
    if not text:
        return None
    
    # Remove common currency symbols and text
    text = re.sub(r'(ريال|SAR|SR|رس)', '', text, flags=re.IGNORECASE)
    
    # Replace Arabic numerals with English
    arabic_to_english = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    text = text.translate(arabic_to_english)
    
    # Extract numbers (including decimals and thousand separators)
    pattern = r'[\d,]+(?:\.\d+)?'
    matches = re.findall(pattern, text)
    
    if not matches:
        return None
    
    # Take the largest number found (likely the price)
    prices = []
    for match in matches:
        try:
            price = float(match.replace(',', ''))
            prices.append(price)
        except ValueError:
            continue
    
    return max(prices) if prices else None


def extract_area(text: str) -> Optional[float]:
    """
    Extract area in square meters from text.
    
    Args:
        text: Text containing area information
        
    Returns:
        Area in square meters or None
    """
    if not text:
        return None
    
    # Replace Arabic numerals
    arabic_to_english = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    text = text.translate(arabic_to_english)
    
    # Look for area patterns
    patterns = [
        r'(\d+(?:\.\d+)?)\s*(?:م²|متر|sqm|m²|m2)',
        r'(\d+(?:\.\d+)?)\s*(?:square\s*meters?)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                continue
    
    return None


def extract_rooms(text: str) -> Dict[str, Optional[int]]:
    """
    Extract bedroom and bathroom counts from text.
    
    Args:
        text: Text containing room information
        
    Returns:
        Dictionary with 'bedrooms' and 'bathrooms' keys
    """
    result = {'bedrooms': None, 'bathrooms': None}
    
    if not text:
        return result
    
    # Replace Arabic numerals
    arabic_to_english = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
    text = text.translate(arabic_to_english)
    
    # Bedroom patterns (Arabic and English)
    bedroom_patterns = [
        r'(\d+)\s*(?:غرف?|غرفة|bedroom|bedrooms|br)',
        r'(?:غرف?|غرفة|bedroom|bedrooms)\s*:?\s*(\d+)',
    ]
    
    for pattern in bedroom_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                result['bedrooms'] = int(match.group(1))
                break
            except ValueError:
                continue
    
    # Bathroom patterns
    bathroom_patterns = [
        r'(\d+)\s*(?:حمام|حمامات|bathroom|bathrooms|ba)',
        r'(?:حمام|حمامات|bathroom|bathrooms)\s*:?\s*(\d+)',
    ]
    
    for pattern in bathroom_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            try:
                result['bathrooms'] = int(match.group(1))
                break
            except ValueError:
                continue
    
    return result


def generate_listing_id(url: str, title: str) -> str:
    """
    Generate unique listing ID from URL and title.
    
    Args:
        url: Source URL
        title: Listing title
        
    Returns:
        Unique hash-based ID
    """
    content = f"{url}:{title}".encode('utf-8')
    return hashlib.md5(content).hexdigest()[:16]


def normalize_neighborhood(name: str) -> str:
    """
    Normalize neighborhood name for consistent matching.
    
    Args:
        name: Neighborhood name
        
    Returns:
        Normalized name
    """
    if not name:
        return ""
    
    # Remove common prefixes/suffixes
    name = re.sub(r'^(حي|Al|الـ)\s+', '', name, flags=re.IGNORECASE)
    
    # Normalize whitespace
    name = ' '.join(name.split())
    
    # Title case
    return name.title()


def parse_saudi_date(date_str: str) -> Optional[datetime]:
    """
    Parse various Saudi date formats.
    
    Args:
        date_str: Date string in various formats
        
    Returns:
        Datetime object or None
    """
    if not date_str:
        return None
    
    # Common date formats
    formats = [
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%d-%m-%Y',
        '%Y/%m/%d',
        '%d %B %Y',
        '%d %b %Y',
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    # Relative dates (Arabic)
    if 'اليوم' in date_str or 'today' in date_str.lower():
        return datetime.now()
    
    if 'أمس' in date_str or 'yesterday' in date_str.lower():
        from datetime import timedelta
        return datetime.now() - timedelta(days=1)
    
    # Try to extract just numbers for relative days
    match = re.search(r'(\d+)\s*(?:يوم|day)', date_str, re.IGNORECASE)
    if match:
        from datetime import timedelta
        days = int(match.group(1))
        return datetime.now() - timedelta(days=days)
    
    return None


def calculate_price_change(old_price: float, new_price: float) -> float:
    """
    Calculate percentage price change.
    
    Args:
        old_price: Previous price
        new_price: Current price
        
    Returns:
        Percentage change
    """
    if old_price == 0:
        return 0.0
    return ((new_price - old_price) / old_price) * 100


def format_price(price: float, currency: str = "SAR") -> str:
    """
    Format price with currency and thousand separators.
    
    Args:
        price: Price value
        currency: Currency code
        
    Returns:
        Formatted price string
    """
    return f"{price:,.2f} {currency}"


def validate_listing_data(data: Dict[str, Any]) -> List[str]:
    """
    Validate listing data and return list of errors.
    
    Args:
        data: Listing data dictionary
        
    Returns:
        List of validation error messages
    """
    errors = []
    
    # Required fields
    required = ['listing_id', 'title', 'price']
    for field in required:
        if field not in data or not data[field]:
            errors.append(f"Missing required field: {field}")
    
    # Price validation
    if 'price' in data:
        try:
            price = float(data['price'])
            if price <= 0:
                errors.append("Price must be positive")
        except (ValueError, TypeError):
            errors.append("Invalid price format")
    
    # Area validation
    if 'area_sqm' in data and data['area_sqm']:
        try:
            area = float(data['area_sqm'])
            if area <= 0:
                errors.append("Area must be positive")
        except (ValueError, TypeError):
            errors.append("Invalid area format")
    
    return errors


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Remove zero-width characters
    text = re.sub(r'[\u200b-\u200f\uFEFF]', '', text)
    
    return text.strip()
