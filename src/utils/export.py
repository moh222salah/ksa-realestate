"""
Export utilities for saving analysis results.
"""

import json
import csv
import sqlite3
import logging
from typing import List, Dict, Any
from pathlib import Path
from datetime import datetime

from ..models import RealEstateListing, MarketTrend

logger = logging.getLogger(__name__)


class DataExporter:
    """Export listings and analysis results to various formats."""
    
    def __init__(self, output_dir: str = 'data'):
        """
        Initialize exporter.
        
        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"DataExporter initialized with output dir: {output_dir}")
    
    def export_to_json(
        self,
        data: List[RealEstateListing] | Dict[str, Any],
        filename: str
    ) -> str:
        """
        Export data to JSON file.
        
        Args:
            data: Listings or dictionary to export
            filename: Output filename
            
        Returns:
            Path to created file
        """
        filepath = self.output_dir / filename
        
        if isinstance(data, list):
            # Convert listings to dictionaries
            export_data = [
                listing.to_dict() if hasattr(listing, 'to_dict') else listing
                for listing in data
            ]
        else:
            export_data = data
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exported {len(export_data) if isinstance(export_data, list) else 'data'} to {filepath}")
        return str(filepath)
    
    def export_to_csv(
        self,
        listings: List[RealEstateListing],
        filename: str
    ) -> str:
        """
        Export listings to CSV file.
        
        Args:
            listings: Listings to export
            filename: Output filename
            
        Returns:
            Path to created file
        """
        filepath = self.output_dir / filename
        
        if not listings:
            logger.warning("No listings to export")
            return str(filepath)
        
        # Define CSV headers
        headers = [
            'listing_id', 'title', 'property_type', 'city', 'neighborhood',
            'price', 'currency', 'price_per_sqm', 'bedrooms', 'bathrooms',
            'area_sqm', 'status', 'listed_date', 'source_platform', 'source_url'
        ]
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            
            for listing in listings:
                row = listing.to_dict()
                # Filter to only include headers
                row = {k: v for k, v in row.items() if k in headers}
                writer.writerow(row)
        
        logger.info(f"Exported {len(listings)} listings to {filepath}")
        return str(filepath)
    
    def export_to_sqlite(
        self,
        listings: List[RealEstateListing],
        db_name: str = 'real_estate.db'
    ) -> str:
        """
        Export listings to SQLite database.
        
        Args:
            listings: Listings to export
            db_name: Database filename
            
        Returns:
            Path to database file
        """
        db_path = self.output_dir / db_name
        
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS listings (
                listing_id TEXT PRIMARY KEY,
                title TEXT,
                property_type TEXT,
                city TEXT,
                neighborhood TEXT,
                district TEXT,
                price REAL,
                currency TEXT,
                price_per_sqm REAL,
                bedrooms INTEGER,
                bathrooms INTEGER,
                area_sqm REAL,
                land_area_sqm REAL,
                building_age INTEGER,
                status TEXT,
                listed_date TEXT,
                updated_date TEXT,
                source_platform TEXT,
                source_url TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert listings
        for listing in listings:
            data = listing.to_dict()
            cursor.execute('''
                INSERT OR REPLACE INTO listings (
                    listing_id, title, property_type, city, neighborhood,
                    district, price, currency, price_per_sqm, bedrooms,
                    bathrooms, area_sqm, status, listed_date,
                    source_platform, source_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('listing_id'),
                data.get('title'),
                data.get('property_type'),
                data.get('city'),
                data.get('neighborhood'),
                data.get('district'),
                data.get('price'),
                data.get('currency'),
                data.get('price_per_sqm'),
                data.get('bedrooms'),
                data.get('bathrooms'),
                data.get('area_sqm'),
                data.get('status'),
                data.get('listed_date'),
                data.get('source_platform'),
                data.get('source_url'),
            ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Exported {len(listings)} listings to SQLite: {db_path}")
        return str(db_path)
    
    def export_trends(
        self,
        trends: Dict[str, MarketTrend],
        filename: str = 'market_trends.json'
    ) -> str:
        """
        Export market trends to JSON.
        
        Args:
            trends: Dictionary of market trends
            filename: Output filename
            
        Returns:
            Path to created file
        """
        export_data = {
            'generated_at': datetime.now().isoformat(),
            'trends': {
                name: trend.to_dict()
                for name, trend in trends.items()
            }
        }
        
        return self.export_to_json(export_data, filename)
