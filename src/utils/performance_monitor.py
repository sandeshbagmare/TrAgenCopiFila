"""
Performance Monitor - System Performance Tracking
=================================================

This module monitors system performance and provides metrics.
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

from config.trading_config import TradingConfig

class PerformanceMonitor:
    """System performance monitoring."""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        self.start_time = time.time()
        self.metrics = {
            'decisions_per_second': 0.0,
            'avg_decision_latency': 0.0,
            'total_decisions': 0,
            'system_uptime': 0.0
        }
        
    async def start(self):
        """Start performance monitoring."""
        self.logger.info("✅ Performance Monitor started")
    
    def record_decision(self, latency_ms: float):
        """Record a trading decision for performance tracking."""
        self.metrics['total_decisions'] += 1
        # Simple running average
        current_avg = self.metrics['avg_decision_latency']
        n = self.metrics['total_decisions']
        self.metrics['avg_decision_latency'] = ((current_avg * (n-1)) + latency_ms) / n
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics."""
        self.metrics['system_uptime'] = time.time() - self.start_time
        return self.metrics.copy()
    
    async def shutdown(self):
        """Shutdown performance monitor."""
        self.logger.info("Performance Monitor shutdown complete")
