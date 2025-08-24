"""
Trading API - REST API for the Trading System
=============================================

FastAPI-based REST API for monitoring and controlling the trading system.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
import uvicorn

from config.trading_config import TradingConfig

class TradingAPI:
    """REST API for the trading system."""
    
    def __init__(self, config: TradingConfig, supervisor_agent, risk_manager, performance_monitor):
        self.config = config
        self.supervisor_agent = supervisor_agent
        self.risk_manager = risk_manager
        self.performance_monitor = performance_monitor
        self.logger = logging.getLogger(__name__)
        
        self.app = FastAPI(
            title="AI Trading System API",
            description="REST API for the AI Trading System",
            version="1.0.0"
        )
        
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup API routes."""
        
        @self.app.get("/")
        async def root():
            return {"message": "AI Trading System API", "version": "1.0.0"}
        
        @self.app.get("/status")
        async def get_status():
            """Get system status."""
            try:
                return {
                    "status": "running",
                    "timestamp": datetime.utcnow(),
                    "trading_mode": self.config.ACTIVE_TRADING_MODE,
                    "performance": self.performance_monitor.get_metrics(),
                    "risk_stats": self.risk_manager.get_risk_statistics(),
                    "supervisor_stats": self.supervisor_agent.get_statistics()
                }
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/health")
        async def health_check():
            """Health check endpoint."""
            return {"status": "healthy", "timestamp": datetime.utcnow()}
    
    async def start(self):
        """Start the API server."""
        try:
            config = uvicorn.Config(
                self.app,
                host=self.config.API_HOST,
                port=self.config.API_PORT,
                log_level="info"
            )
            server = uvicorn.Server(config)
            
            self.logger.info(f"🌐 API server starting on {self.config.API_HOST}:{self.config.API_PORT}")
            await server.serve()
            
        except Exception as e:
            self.logger.error(f"API server failed: {e}")
    
    async def shutdown(self):
        """Shutdown API server."""
        self.logger.info("API server shutdown complete")
