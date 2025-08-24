"""
Database Manager - Simple SQLite Implementation
==============================================

Simple database manager for development and testing.
Uses SQLite for easy setup without external dependencies.
"""

import sqlite3
import asyncio
import logging
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import pandas as pd

from config.trading_config import TradingConfig

class DatabaseManager:
    """Simple SQLite database manager for the trading system."""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Use SQLite for simplicity
        self.db_path = Path("data") / "trading_system.db"
        self.db_path.parent.mkdir(exist_ok=True)
        
        self.connection: Optional[sqlite3.Connection] = None
        
    async def initialize(self):
        """Initialize database and create tables."""
        try:
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row  # Enable dict-like access
            
            await self._create_tables()
            
            self.logger.info(f"✅ Database initialized: {self.db_path}")
            
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            raise
    
    async def _create_tables(self):
        """Create necessary database tables."""
        try:
            cursor = self.connection.cursor()
            
            # Market data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    open REAL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume INTEGER,
                    source TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Trades table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    timestamp DATETIME NOT NULL,
                    order_type TEXT,
                    status TEXT DEFAULT 'pending',
                    source_agent TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Risk events table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS risk_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    symbol TEXT,
                    description TEXT,
                    risk_level TEXT,
                    timestamp DATETIME NOT NULL,
                    data TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Model performance table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS model_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_name TEXT NOT NULL,
                    accuracy REAL,
                    precision_score REAL,
                    recall_score REAL,
                    f1_score REAL,
                    training_date DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            self.connection.commit()
            self.logger.info("✅ Database tables created")
            
        except Exception as e:
            self.logger.error(f"Table creation failed: {e}")
            raise
    
    async def store_market_data(self, data: Dict[str, Dict[str, Any]]):
        """Store market data."""
        try:
            cursor = self.connection.cursor()
            
            for symbol, symbol_data in data.items():
                cursor.execute("""
                    INSERT INTO market_data 
                    (symbol, timestamp, open, high, low, close, volume, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    symbol,
                    symbol_data.get('timestamp', datetime.utcnow()),
                    symbol_data.get('open'),
                    symbol_data.get('high'), 
                    symbol_data.get('low'),
                    symbol_data.get('price'),  # close price
                    symbol_data.get('volume'),
                    symbol_data.get('source', 'unknown')
                ))
            
            self.connection.commit()
            
        except Exception as e:
            self.logger.error(f"Market data storage failed: {e}")
    
    async def log_trade(self, trade_data: Dict[str, Any]):
        """Log a trade."""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                INSERT INTO trades 
                (symbol, side, quantity, price, timestamp, order_type, status, source_agent)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade_data.get('symbol'),
                trade_data.get('side'),
                trade_data.get('quantity'),
                trade_data.get('price'),
                trade_data.get('timestamp', datetime.utcnow()),
                trade_data.get('order_type'),
                trade_data.get('status', 'pending'),
                trade_data.get('source_agent')
            ))
            
            self.connection.commit()
            
        except Exception as e:
            self.logger.error(f"Trade logging failed: {e}")
    
    async def log_risk_event(self, event_type: str, symbol: str, description: str, 
                            risk_level: str, data: Dict[str, Any] = None):
        """Log a risk management event."""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                INSERT INTO risk_events 
                (event_type, symbol, description, risk_level, timestamp, data)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                event_type,
                symbol,
                description,
                risk_level,
                datetime.utcnow(),
                json.dumps(data) if data else None
            ))
            
            self.connection.commit()
            
        except Exception as e:
            self.logger.error(f"Risk event logging failed: {e}")
    
    async def get_recent_trades(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent trades."""
        try:
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT * FROM trades 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
            
        except Exception as e:
            self.logger.error(f"Trade retrieval failed: {e}")
            return []
    
    async def close(self):
        """Close database connection."""
        try:
            if self.connection:
                self.connection.close()
                self.logger.info("Database connection closed")
                
        except Exception as e:
            self.logger.error(f"Database close error: {e}")
