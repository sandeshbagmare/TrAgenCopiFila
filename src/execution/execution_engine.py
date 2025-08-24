"""
Execution Engine - Trade Execution
==================================

This module handles trade execution with paper trading and live trading capabilities.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from config.trading_config import TradingConfig
from src.risk.risk_manager import TradeProposal

@dataclass
class ExecutionResult:
    """Result of trade execution."""
    success: bool
    order_id: Optional[str] = None
    message: str = ""
    timestamp: Optional[datetime] = None

class ExecutionEngine:
    """Trade execution engine with paper and live trading support."""
    
    def __init__(self, config: TradingConfig, database_manager, risk_manager):
        self.config = config
        self.database_manager = database_manager
        self.risk_manager = risk_manager
        self.logger = logging.getLogger(__name__)
        
        self.execution_count = 0
        self.paper_portfolio = {
            'cash': 1000000.0,  # 10L starting cash
            'positions': {},
            'total_value': 1000000.0
        }
        
    async def initialize(self):
        """Initialize execution engine."""
        self.logger.info(f"Execution Engine initialized (mode: {self.config.ACTIVE_TRADING_MODE})")
    
    async def execute_trade(self, trade_proposal: TradeProposal) -> ExecutionResult:
        """Execute a trade after risk approval."""
        try:
            # Risk manager approval is mandatory
            risk_assessment = await self.risk_manager.evaluate_trade(trade_proposal)
            
            if not risk_assessment.approved:
                return ExecutionResult(
                    success=False,
                    message=f"Risk manager veto: {risk_assessment.recommendation}",
                    timestamp=datetime.utcnow()
                )
            
            # Execute based on trading mode
            if self.config.ACTIVE_TRADING_MODE == "paper":
                result = await self._execute_paper_trade(trade_proposal)
            elif self.config.ACTIVE_TRADING_MODE == "live":
                result = await self._execute_live_trade(trade_proposal)
            else:
                return ExecutionResult(
                    success=False,
                    message=f"Unknown trading mode: {self.config.ACTIVE_TRADING_MODE}",
                    timestamp=datetime.utcnow()
                )
            
            # Log the trade
            if result.success:
                self.execution_count += 1
                await self._log_trade(trade_proposal, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Trade execution failed: {e}")
            return ExecutionResult(
                success=False,
                message=f"Execution error: {e}",
                timestamp=datetime.utcnow()
            )
    
    async def _execute_paper_trade(self, trade: TradeProposal) -> ExecutionResult:
        """Execute trade in paper trading mode."""
        try:
            trade_value = trade.quantity * trade.price
            
            if trade.side.lower() == 'buy':
                # Check if we have enough cash
                if self.paper_portfolio['cash'] < trade_value:
                    return ExecutionResult(
                        success=False,
                        message="Insufficient cash for paper trade",
                        timestamp=datetime.utcnow()
                    )
                
                # Execute buy
                self.paper_portfolio['cash'] -= trade_value
                current_position = self.paper_portfolio['positions'].get(trade.symbol, 0)
                self.paper_portfolio['positions'][trade.symbol] = current_position + trade.quantity
                
            elif trade.side.lower() == 'sell':
                # Check if we have enough shares
                current_position = self.paper_portfolio['positions'].get(trade.symbol, 0)
                if current_position < trade.quantity:
                    return ExecutionResult(
                        success=False,
                        message="Insufficient shares for paper trade",
                        timestamp=datetime.utcnow()
                    )
                
                # Execute sell
                self.paper_portfolio['cash'] += trade_value
                self.paper_portfolio['positions'][trade.symbol] = current_position - trade.quantity
                
                # Remove position if zero
                if self.paper_portfolio['positions'][trade.symbol] == 0:
                    del self.paper_portfolio['positions'][trade.symbol]
            
            order_id = f"PAPER_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{trade.symbol}"
            
            self.logger.info(f"📄 Paper trade executed: {trade.symbol} {trade.side} {trade.quantity} @ {trade.price}")
            
            return ExecutionResult(
                success=True,
                order_id=order_id,
                message="Paper trade executed successfully",
                timestamp=datetime.utcnow()
            )
            
        except Exception as e:
            return ExecutionResult(
                success=False,
                message=f"Paper trade error: {e}",
                timestamp=datetime.utcnow()
            )
    
    async def _execute_live_trade(self, trade: TradeProposal) -> ExecutionResult:
        """Execute trade in live trading mode via Upstox."""
        try:
            if not self.config.has_upstox_keys():
                return ExecutionResult(
                    success=False,
                    message="Upstox API keys not configured for live trading",
                    timestamp=datetime.utcnow()
                )
            
            # Initialize Upstox client if not already done
            if not hasattr(self, 'upstox_client'):
                await self._initialize_upstox_client()
            
            # Convert symbol format for Upstox
            upstox_symbol = self._convert_to_upstox_symbol(trade.symbol)
            
            # Place order via Upstox API
            order_data = {
                "quantity": trade.quantity,
                "product": "I",  # Intraday
                "validity": "DAY",
                "price": trade.price if trade.order_type == "limit" else "0",
                "tag": "AI_TRADING_SYSTEM",
                "instrument_token": upstox_symbol,
                "order_type": trade.order_type.upper(),
                "transaction_type": trade.side.upper(),
                "disclosed_quantity": 0,
                "trigger_price": "0",
                "is_amo": False
            }
            
            # Execute the order
            order_response = await self._place_upstox_order(order_data)
            
            if order_response.get('status') == 'success':
                order_id = order_response.get('data', {}).get('order_id')
                
                # Track order status
                await self._track_order_status(order_id)
                
                self.logger.info(f"🚀 Live trade executed: {trade.symbol} {trade.side} {trade.quantity} @ {trade.price}")
                
                return ExecutionResult(
                    success=True,
                    order_id=order_id,
                    message="Live trade executed successfully",
                    timestamp=datetime.utcnow()
                )
            else:
                error_msg = order_response.get('message', 'Unknown error')
                return ExecutionResult(
                    success=False,
                    message=f"Live trade failed: {error_msg}",
                    timestamp=datetime.utcnow()
                )
            
        except Exception as e:
            self.logger.error(f"Live trade execution failed: {e}")
            return ExecutionResult(
                success=False,
                message=f"Live trade error: {e}",
                timestamp=datetime.utcnow()
            )
    
    async def _log_trade(self, trade: TradeProposal, result: ExecutionResult):
        """Log executed trade to database."""
        try:
            trade_data = {
                'symbol': trade.symbol,
                'side': trade.side,
                'quantity': trade.quantity,
                'price': trade.price,
                'timestamp': trade.timestamp,
                'order_type': trade.order_type,
                'status': 'executed' if result.success else 'failed',
                'source_agent': trade.source_agent
            }
            
            if self.database_manager:
                await self.database_manager.log_trade(trade_data)
            
        except Exception as e:
            self.logger.error(f"Trade logging failed: {e}")
    
    def get_portfolio_status(self) -> Dict[str, Any]:
        """Get current portfolio status."""
        if self.config.ACTIVE_TRADING_MODE == "paper":
            return {
                'mode': 'paper',
                'cash': self.paper_portfolio['cash'],
                'positions': self.paper_portfolio['positions'],
                'total_executions': self.execution_count
            }
        else:
            return {
                'mode': 'live',
                'total_executions': self.execution_count,
                'note': 'Live portfolio status requires Upstox API integration'
            }
    
    async def shutdown(self):
        """Shutdown execution engine."""
        self.logger.info("Execution Engine shutdown complete")
    
    async def _initialize_upstox_client(self):
        """Initialize Upstox API client."""
        try:
            import requests
            import json
            
            # Upstox API configuration
            self.upstox_base_url = "https://api.upstox.com/v2"
            self.upstox_headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.UPSTOX_API_KEY}"
            }
            
            # Test connection
            response = requests.get(
                f"{self.upstox_base_url}/user/profile",
                headers=self.upstox_headers
            )
            
            if response.status_code == 200:
                self.logger.info("✅ Upstox client initialized successfully")
            else:
                raise Exception(f"Upstox authentication failed: {response.status_code}")
                
        except Exception as e:
            self.logger.error(f"Upstox client initialization failed: {e}")
            raise
    
    def _convert_to_upstox_symbol(self, yahoo_symbol: str) -> str:
        """Convert Yahoo Finance symbol to Upstox format."""
        # Remove .NS suffix and convert to Upstox format
        if yahoo_symbol.endswith('.NS'):
            base_symbol = yahoo_symbol[:-3]
            # Map to Upstox instrument token (simplified)
            # In production, you'd maintain a proper symbol mapping
            return f"NSE_EQ|INE{base_symbol}01"
        return yahoo_symbol
    
    async def _place_upstox_order(self, order_data: dict) -> dict:
        """Place order via Upstox API."""
        try:
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.upstox_base_url}/order/place",
                    headers=self.upstox_headers,
                    json=order_data
                ) as response:
                    return await response.json()
                    
        except Exception as e:
            self.logger.error(f"Upstox order placement failed: {e}")
            return {"status": "error", "message": str(e)}
    
    async def _track_order_status(self, order_id: str):
        """Track order status until completion."""
        try:
            import aiohttp
            import asyncio
            
            max_attempts = 10
            attempt = 0
            
            while attempt < max_attempts:
                async with aiohttp.ClientSession() as session:
                    async with session.get(
                        f"{self.upstox_base_url}/order/details/{order_id}",
                        headers=self.upstox_headers
                    ) as response:
                        order_status = await response.json()
                        
                        if order_status.get('data', {}).get('order_status') in ['COMPLETE', 'CANCELLED', 'REJECTED']:
                            self.logger.info(f"Order {order_id} status: {order_status.get('data', {}).get('order_status')}")
                            break
                        
                        await asyncio.sleep(2)  # Wait 2 seconds before next check
                        attempt += 1
                        
        except Exception as e:
            self.logger.error(f"Order tracking failed: {e}")
    
    def enable_live_trading(self) -> bool:
        """Enable live trading mode with safety checks."""
        if not self.config.has_upstox_keys():
            self.logger.error("Cannot enable live trading: Upstox API keys not configured")
            return False
        
        # Additional safety checks
        if self.config.ACTIVE_TRADING_MODE != "live":
            self.logger.warning("Trading mode is not set to 'live' in configuration")
            return False
        
        self.logger.info("🚀 Live trading mode enabled")
        return True
    
    def get_live_portfolio(self) -> dict:
        """Get live portfolio from Upstox."""
        try:
            if not hasattr(self, 'upstox_client'):
                return {"error": "Upstox client not initialized"}
            
            # TODO: Implement live portfolio fetching
            return {
                "status": "live_portfolio_ready",
                "note": "Live portfolio integration ready for Upstox API"
            }
            
        except Exception as e:
            self.logger.error(f"Live portfolio fetch failed: {e}")
            return {"error": str(e)}
