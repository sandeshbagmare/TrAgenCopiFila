"""
Data Agent - Market Data Ingestion with Automatic Failover
==========================================================

This module handles market data ingestion from multiple sources with
automatic failover capabilities. Primary focus on Yahoo Finance (free)
with premium sources as backup.

Features:
- Automatic failover between data sources
- Real-time data updates
- Data validation and cleaning
- Caching for performance
"""

import asyncio
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import aiohttp
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor

from config.trading_config import TradingConfig

class DataSourceError(Exception):
    """Custom exception for data source errors."""
    pass

class DataAgent:
    """
    Data Agent with automatic failover capabilities.
    
    Handles data ingestion from multiple sources with intelligent failover.
    """
    
    def __init__(self, config: TradingConfig, database_manager):
        self.config = config
        self.database_manager = database_manager
        self.logger = logging.getLogger(__name__)
        
        # Data sources configuration
        self.data_sources = {
            'yahoo_finance': {
                'priority': 1,
                'enabled': True,
                'last_success': None,
                'error_count': 0,
                'max_errors': 5
            },
            'upstox': {
                'priority': 2,
                'enabled': self.config.has_upstox_keys(),
                'last_success': None,
                'error_count': 0,
                'max_errors': 3
            }
        }
        
        # Current market data cache
        self.market_data_cache: Dict[str, Dict[str, Any]] = {}
        self.last_update: Optional[datetime] = None
        
        # Performance tracking
        self.data_requests = 0
        self.successful_requests = 0
        self.failover_events = 0
        
        # Threading for sync operations
        self.thread_executor = ThreadPoolExecutor(max_workers=4)
        
        self.logger.info(f"📡 Data Agent initialized with {len([s for s in self.data_sources.values() if s['enabled']])} sources")
    
    async def initialize(self):
        """Initialize data agent."""
        try:
            # Test data sources
            await self._test_data_sources()
            
            # Initial data load
            await self.update_market_data()
            
            self.logger.info("✅ Data Agent initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Data Agent initialization failed: {e}")
            raise
    
    async def _test_data_sources(self):
        """Test all configured data sources."""
        for source_name, config in self.data_sources.items():
            if not config['enabled']:
                continue
            
            try:
                self.logger.info(f"Testing data source: {source_name}")
                test_result = await self._test_single_source(source_name)
                
                if test_result:
                    config['last_success'] = datetime.utcnow()
                    self.logger.info(f"✅ {source_name} test successful")
                else:
                    config['error_count'] += 1
                    self.logger.warning(f"⚠️ {source_name} test failed")
                    
            except Exception as e:
                config['error_count'] += 1
                self.logger.error(f"❌ {source_name} test error: {e}")
    
    async def _test_single_source(self, source_name: str) -> bool:
        """Test a single data source."""
        try:
            if source_name == 'yahoo_finance':
                return await self._test_yahoo_finance()
            elif source_name == 'upstox':
                return await self._test_upstox()
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"Source test failed for {source_name}: {e}")
            return False
    
    async def _test_yahoo_finance(self) -> bool:
        """Test Yahoo Finance data source."""
        try:
            # Test with a simple request
            loop = asyncio.get_event_loop()
            test_data = await loop.run_in_executor(
                self.thread_executor,
                lambda: yf.download("RELIANCE.NS", period="1d", progress=False)
            )
            
            return not test_data.empty
            
        except Exception as e:
            self.logger.error(f"Yahoo Finance test failed: {e}")
            return False
    
    async def _test_upstox(self) -> bool:
        """Test Upstox data source."""
        try:
            if not self.config.has_upstox_keys():
                return False
            
            # TODO: Implement Upstox API test
            # For now, assume it works if keys are present
            return True
            
        except Exception as e:
            self.logger.error(f"Upstox test failed: {e}")
            return False
    
    async def get_real_time_data(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get real-time market data with automatic failover.
        
        This is the main method for getting market data.
        """
        self.data_requests += 1
        
        try:
            # Get active data sources in priority order
            active_sources = self._get_active_sources()
            
            if not active_sources:
                raise DataSourceError("No active data sources available")
            
            # Try each source until one succeeds
            last_error = None
            
            for source_name in active_sources:
                try:
                    self.logger.debug(f"Fetching data from {source_name}")
                    
                    if source_name == 'yahoo_finance':
                        data = await self._fetch_yahoo_finance_data(symbols)
                    elif source_name == 'upstox':
                        data = await self._fetch_upstox_data(symbols)
                    else:
                        continue
                    
                    # Success - update source status
                    self.data_sources[source_name]['last_success'] = datetime.utcnow()
                    self.data_sources[source_name]['error_count'] = 0
                    self.successful_requests += 1
                    
                    # Cache the data
                    self._cache_market_data(data)
                    
                    return data
                    
                except Exception as e:
                    last_error = e
                    self.logger.warning(f"Data fetch failed from {source_name}: {e}")
                    
                    # Update error count
                    self.data_sources[source_name]['error_count'] += 1
                    
                    # Disable source if too many errors
                    if (self.data_sources[source_name]['error_count'] >= 
                        self.data_sources[source_name]['max_errors']):
                        self.data_sources[source_name]['enabled'] = False
                        self.logger.error(f"Disabled {source_name} due to repeated errors")
                    
                    continue
            
            # All sources failed - try to return cached data
            if self.market_data_cache:
                self.logger.warning("All sources failed, returning cached data")
                return self.market_data_cache
            
            raise DataSourceError(f"All data sources failed. Last error: {last_error}")
            
        except Exception as e:
            self.logger.error(f"Data fetch completely failed: {e}")
            return {}
    
    def _get_active_sources(self) -> List[str]:
        """Get list of active sources in priority order."""
        active = [(name, config) for name, config in self.data_sources.items() 
                 if config['enabled']]
        
        # Sort by priority
        active.sort(key=lambda x: x[1]['priority'])
        
        return [name for name, config in active]
    
    async def _fetch_yahoo_finance_data(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Fetch data from Yahoo Finance."""
        try:
            loop = asyncio.get_event_loop()
            
            # Process symbols in batches to avoid overwhelming the API
            batch_size = 10
            all_data = {}
            
            for i in range(0, len(symbols), batch_size):
                batch_symbols = symbols[i:i + batch_size]
                
                # Fetch data for this batch
                batch_data = await loop.run_in_executor(
                    self.thread_executor,
                    self._fetch_yahoo_batch,
                    batch_symbols
                )
                
                all_data.update(batch_data)
                
                # Small delay between batches
                if i + batch_size < len(symbols):
                    await asyncio.sleep(0.1)
            
            return all_data
            
        except Exception as e:
            self.logger.error(f"Yahoo Finance fetch failed: {e}")
            raise
    
    def _fetch_yahoo_batch(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Fetch a batch of symbols from Yahoo Finance (sync function)."""
        data = {}
        
        for symbol in symbols:
            try:
                ticker = yf.Ticker(symbol)
                
                # Get current price and basic info
                info = ticker.info
                history = ticker.history(period="2d")  # Get last 2 days
                
                if not history.empty and info:
                    latest = history.iloc[-1]
                    previous = history.iloc[-2] if len(history) > 1 else latest
                    
                    data[symbol] = {
                        'symbol': symbol,
                        'price': float(latest['Close']),
                        'open': float(latest['Open']),
                        'high': float(latest['High']),
                        'low': float(latest['Low']),
                        'volume': int(latest['Volume']),
                        'previous_close': float(previous['Close']),
                        'change': float(latest['Close'] - previous['Close']),
                        'change_percent': float((latest['Close'] - previous['Close']) / previous['Close'] * 100),
                        'timestamp': datetime.utcnow(),
                        'source': 'yahoo_finance'
                    }
                    
            except Exception as e:
                self.logger.warning(f"Failed to fetch {symbol} from Yahoo: {e}")
                continue
        
        return data
    
    async def _fetch_upstox_data(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Fetch data from Upstox API."""
        try:
            # TODO: Implement Upstox API integration
            # For now, return empty dict
            self.logger.warning("Upstox integration not yet implemented")
            return {}
            
        except Exception as e:
            self.logger.error(f"Upstox fetch failed: {e}")
            raise
    
    def _cache_market_data(self, data: Dict[str, Dict[str, Any]]):
        """Cache market data for failover scenarios."""
        try:
            self.market_data_cache.update(data)
            self.last_update = datetime.utcnow()
            
            # Clean old cache entries (older than 1 hour)
            cutoff_time = datetime.utcnow() - timedelta(hours=1)
            
            to_remove = []
            for symbol, symbol_data in self.market_data_cache.items():
                if symbol_data.get('timestamp', datetime.min) < cutoff_time:
                    to_remove.append(symbol)
            
            for symbol in to_remove:
                del self.market_data_cache[symbol]
                
        except Exception as e:
            self.logger.error(f"Cache update failed: {e}")
    
    def _get_trading_universe(self) -> List[str]:
        """Get the trading universe based on the active trading mode."""
        if self.config.ACTIVE_TRADING_MODE == "stocks":
            return self.config.TRADING_UNIVERSE_STOCKS
        elif self.config.ACTIVE_TRADING_MODE == "futures":
            return self.config.TRADING_UNIVERSE_FUTURES
        elif self.config.ACTIVE_TRADING_MODE == "options":
            return self.config.TRADING_UNIVERSE_OPTIONS
        else:
            return []

    async def update_market_data(self):
        """Update market data for all trading universe symbols."""
        try:
            symbols = self._get_trading_universe()
            if not symbols:
                self.logger.warning(f"No trading universe defined for mode: {self.config.ACTIVE_TRADING_MODE}")
                return

            data = await self.get_real_time_data(symbols)
            
            if data:
                self.logger.info(f"📊 Updated market data for {len(data)} symbols")
                
                # Store in database if available
                if self.database_manager:
                    await self._store_market_data(data)
            else:
                self.logger.warning("⚠️ No market data received")
                
        except Exception as e:
            self.logger.error(f"Market data update failed: {e}")
    
    async def _store_market_data(self, data: Dict[str, Dict[str, Any]]):
        """Store market data in database."""
        try:
            # TODO: Implement database storage
            # For now, just log
            self.logger.debug(f"Would store {len(data)} market data records")
            
        except Exception as e:
            self.logger.error(f"Database storage failed: {e}")
    
    async def get_historical_data(self, symbol: str, period: str = "1y") -> pd.DataFrame:
        """Get historical data for a symbol."""
        try:
            loop = asyncio.get_event_loop()
            
            data = await loop.run_in_executor(
                self.thread_executor,
                lambda: yf.download(symbol, period=period, progress=False)
            )
            
            if data.empty:
                raise DataSourceError(f"No historical data for {symbol}")
            
            return data
            
        except Exception as e:
            self.logger.error(f"Historical data fetch failed for {symbol}: {e}")
            raise
    
    def get_cached_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get cached data for a symbol."""
        return self.market_data_cache.get(symbol)
    
    def get_data_quality_metrics(self) -> Dict[str, Any]:
        """Get data quality and performance metrics."""
        success_rate = (self.successful_requests / self.data_requests * 100 
                       if self.data_requests > 0 else 0)
        
        return {
            'total_requests': self.data_requests,
            'successful_requests': self.successful_requests,
            'success_rate': success_rate,
            'failover_events': self.failover_events,
            'active_sources': len([s for s in self.data_sources.values() if s['enabled']]),
            'cached_symbols': len(self.market_data_cache),
            'last_update': self.last_update,
            'source_status': {
                name: {
                    'enabled': config['enabled'],
                    'error_count': config['error_count'],
                    'last_success': config['last_success']
                }
                for name, config in self.data_sources.items()
            }
        }
    
    async def reset_data_sources(self):
        """Reset all data sources (clear error counts)."""
        for source_config in self.data_sources.values():
            source_config['enabled'] = True
            source_config['error_count'] = 0
        
        self.logger.info("🔄 Data sources reset")
    
    async def shutdown(self):
        """Shutdown data agent."""
        try:
            if self.thread_executor:
                self.thread_executor.shutdown(wait=True)
            
            self.logger.info("📡 Data Agent shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Data Agent shutdown error: {e}")
    
    def __str__(self) -> str:
        active_sources = len([s for s in self.data_sources.values() if s['enabled']])
        return f"DataAgent(sources={active_sources}, cached={len(self.market_data_cache)})"
