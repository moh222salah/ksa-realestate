"""
Data models for real estate listings and analysis.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class PropertyType(Enum):
    """Types of properties."""
    APARTMENT = "apartment"
    VILLA = "villa"
    TOWNHOUSE = "townhouse"
    LAND = "land"
    COMMERCIAL = "commercial"
    OFFICE = "office"


class ListingStatus(Enum):
    """Status of property listing."""
    ACTIVE = "active"
    PENDING = "pending"
    SOLD = "sold"
    EXPIRED = "expired"


@dataclass
class Location:
    """Geographic location information."""
    city: str
    neighborhood: str
    district: Optional[str] = None
    street: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    def __str__(self) -> str:
        parts = [self.neighborhood, self.city]
        if self.district:
            parts.insert(0, self.district)
        return ", ".join(parts)


@dataclass
class PropertyDetails:
    """Detailed property specifications."""
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    area_sqm: Optional[float] = None
    land_area_sqm: Optional[float] = None
    building_age: Optional[int] = None
    floors: Optional[int] = None
    parking_spaces: Optional[int] = None
    furnished: bool = False
    pool: bool = False
    garden: bool = False
    elevator: bool = False
    
    @property
    def total_rooms(self) -> int:
        """Calculate total number of rooms."""
        return (self.bedrooms or 0) + (self.bathrooms or 0)


@dataclass
class PriceHistory:
    """Historical price data for a listing."""
    date: datetime
    price: float
    price_per_sqm: Optional[float] = None
    change_percent: Optional[float] = None
    
    def __post_init__(self):
        if self.price_per_sqm is None and hasattr(self, '_area'):
            if self._area and self._area > 0:
                self.price_per_sqm = self.price / self._area


@dataclass
class RealEstateListing:
    """Complete real estate listing information."""
    listing_id: str
    title: str
    property_type: PropertyType
    location: Location
    price: float
    currency: str = "SAR"
    details: Optional[PropertyDetails] = None
    description: Optional[str] = None
    status: ListingStatus = ListingStatus.ACTIVE
    source_url: Optional[str] = None
    source_platform: Optional[str] = None
    listed_date: Optional[datetime] = None
    updated_date: Optional[datetime] = None
    price_history: List[PriceHistory] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    features: List[str] = field(default_factory=list)
    contact_info: Dict[str, str] = field(default_factory=dict)
    
    @property
    def price_per_sqm(self) -> Optional[float]:
        """Calculate price per square meter."""
        if self.details and self.details.area_sqm and self.details.area_sqm > 0:
            return self.price / self.details.area_sqm
        return None
    
    @property
    def age_days(self) -> Optional[int]:
        """Calculate listing age in days."""
        if self.listed_date:
            return (datetime.now() - self.listed_date).days
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert listing to dictionary."""
        return {
            'listing_id': self.listing_id,
            'title': self.title,
            'property_type': self.property_type.value,
            'city': self.location.city,
            'neighborhood': self.location.neighborhood,
            'district': self.location.district,
            'price': self.price,
            'currency': self.currency,
            'price_per_sqm': self.price_per_sqm,
            'bedrooms': self.details.bedrooms if self.details else None,
            'bathrooms': self.details.bathrooms if self.details else None,
            'area_sqm': self.details.area_sqm if self.details else None,
            'status': self.status.value,
            'listed_date': self.listed_date.isoformat() if self.listed_date else None,
            'source_platform': self.source_platform,
            'source_url': self.source_url,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RealEstateListing':
        """Create listing from dictionary."""
        location = Location(
            city=data.get('city', ''),
            neighborhood=data.get('neighborhood', ''),
            district=data.get('district'),
        )
        
        details = PropertyDetails(
            bedrooms=data.get('bedrooms'),
            bathrooms=data.get('bathrooms'),
            area_sqm=data.get('area_sqm'),
        )
        
        return cls(
            listing_id=data['listing_id'],
            title=data['title'],
            property_type=PropertyType(data.get('property_type', 'apartment')),
            location=location,
            price=data['price'],
            currency=data.get('currency', 'SAR'),
            details=details,
            status=ListingStatus(data.get('status', 'active')),
            listed_date=datetime.fromisoformat(data['listed_date']) if data.get('listed_date') else None,
            source_platform=data.get('source_platform'),
            source_url=data.get('source_url'),
        )


@dataclass
class PriceStatistics:
    """Statistical summary of price data."""
    mean: float
    median: float
    min_price: float
    max_price: float
    std_dev: float
    count: int
    percentile_25: float
    percentile_75: float
    
    @property
    def iqr(self) -> float:
        """Interquartile range."""
        return self.percentile_75 - self.percentile_25
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            'mean': round(self.mean, 2),
            'median': round(self.median, 2),
            'min': round(self.min_price, 2),
            'max': round(self.max_price, 2),
            'std_dev': round(self.std_dev, 2),
            'count': self.count,
            'q1': round(self.percentile_25, 2),
            'q3': round(self.percentile_75, 2),
            'iqr': round(self.iqr, 2),
        }


@dataclass
class MarketTrend:
    """Market trend analysis results."""
    location: str
    property_type: PropertyType
    time_period: str
    statistics: PriceStatistics
    price_change_percent: Optional[float] = None
    listings_count: int = 0
    avg_days_on_market: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'location': self.location,
            'property_type': self.property_type.value,
            'time_period': self.time_period,
            'statistics': self.statistics.to_dict(),
            'price_change_percent': round(self.price_change_percent, 2) if self.price_change_percent else None,
            'listings_count': self.listings_count,
            'avg_days_on_market': round(self.avg_days_on_market, 2) if self.avg_days_on_market else None,
        }
