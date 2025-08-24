"""
Hybrid Trading Manager - Paper + Live Trading Simultaneously
============================================================

This module enables simultaneous paper and live trading to measure
accuracy and performance comparison between simulated and real trades.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from config.trading_config import TradingConfig
from src.risk.risk_manager import TradeProposal
from src.execution.execution_engine import ExecutionEngine, ExecutionResult

@dataclass
class HybridExecutionResult:
    """Result of hybrid execution (both paper and live)."""
    paper_result: ExecutionResult
    live_result: Optional[ExecutionResult] = None
    accuracy_tracking: Optional[Dict[str, Any]] = None

class HybridTradingManager:
    """
    Manages both paper and live trading simultaneously.
    
    This allows for:
    1. Live trading with real money
    2. Paper trading for accuracy measurement
    3. Performance comparison
    4. Risk-free strategy validation
    """
    
    def __init__(self, config: TradingConfig, database_manager, risk_manager):
        self.config = config
        self.database_manager = database_manager
        self.risk_manager = risk_manager
        self.logger = logging.getLogger(__name__)
        
        # Create separate execution engines
        self.paper_engine = ExecutionEngine(config, database_manager, risk_manager)
        self.live_engine = None
        
        # Hybrid mode settings
        self.hybrid_mode_enabled = False
        self.live_trading_enabled = config.ACTIVE_TRADING_MODE == "live"
        self.paper_tracking_enabled = True
        
        # Performance tracking
        self.paper_portfolio = {"cash": 1000000.0, "positions": {}, "pnl": 0.0}
        self.live_portfolio = {"cash": 0.0, "positions": {}, "pnl": 0.0}
        self.accuracy_metrics = {
            "total_signals": 0,
            "paper_executed": 0,
            "live_executed": 0,
            "paper_pnl": 0.0,
            "live_pnl": 0.0,
            "accuracy_score": 0.0
        }
        
        # Position size scaling for live vs paper
        self.live_scale_factor = 0.1  # Live trades are 10% of paper size by default
        
    async def initialize(self):
        """Initialize hybrid trading manager."""
        try:
            # Initialize paper engine
            await self.paper_engine.initialize()
            
            # Initialize live engine if live trading enabled
            if self.live_trading_enabled and self.config.has_upstox_keys():
                live_config = self.config
                live_config.ACTIVE_TRADING_MODE = "live"
                self.live_engine = ExecutionEngine(live_config, self.database_manager, self.risk_manager)
                await self.live_engine.initialize()
                await self.live_engine._initialize_upstox_client()
                self.hybrid_mode_enabled = True
                self.logger.info("🔄 Hybrid trading mode enabled (Paper + Live)")
            else:
                self.logger.info("📄 Paper trading only mode enabled")
            
        except Exception as e:
            self.logger.error(f"Hybrid trading initialization failed: {e}")
            raise
    
    async def execute_hybrid_trade(self, trade_proposal: TradeProposal) -> HybridExecutionResult:
        """
        Execute trade in both paper and live modes (if enabled).
        
        This allows real-time accuracy measurement and risk-free validation.
        """
        try:
            self.accuracy_metrics["total_signals"] += 1
            
            # Always execute paper trade for tracking
            paper_result = await self.paper_engine.execute_trade(trade_proposal)
            
            live_result = None
            accuracy_data = None
            
            # Execute live trade if hybrid mode enabled
            if self.hybrid_mode_enabled and self.live_engine:
                # Scale down position size for live trading
                live_trade = self._scale_trade_for_live(trade_proposal)
                live_result = await self.live_engine.execute_trade(live_trade)
                
                # Track accuracy metrics
                accuracy_data = await self._update_accuracy_metrics(
                    trade_proposal, paper_result, live_result
                )
            
            # Update performance tracking
            await self._update_performance_tracking(trade_proposal, paper_result, live_result)
            
            return HybridExecutionResult(
                paper_result=paper_result,
                live_result=live_result,
                accuracy_tracking=accuracy_data
            )
            
        except Exception as e:
            self.logger.error(f"Hybrid trade execution failed: {e}")
            return HybridExecutionResult(
                paper_result=ExecutionResult(success=False, message=f"Hybrid execution error: {e}")
            )
    
    def _scale_trade_for_live(self, trade: TradeProposal) -> TradeProposal:
        """Scale trade size for live execution."""
        scaled_quantity = max(1, int(trade.quantity * self.live_scale_factor))
        
        return TradeProposal(
            symbol=trade.symbol,
            side=trade.side,
            quantity=scaled_quantity,
            price=trade.price,
            order_type=trade.order_type,
            timestamp=trade.timestamp,
            confidence=trade.confidence,
            source_agent=f"{trade.source_agent}_live",
            stop_loss=trade.stop_loss,
            take_profit=trade.take_profit
        )
    
    async def _update_accuracy_metrics(self, trade: TradeProposal, 
                                     paper_result: ExecutionResult, 
                                     live_result: Optional[ExecutionResult]) -> Dict[str, Any]:
        """Update accuracy tracking metrics."""
        try:
            if paper_result.success:
                self.accuracy_metrics["paper_executed"] += 1
            
            if live_result and live_result.success:
                self.accuracy_metrics["live_executed"] += 1
            
            # Calculate execution accuracy
            execution_accuracy = (
                self.accuracy_metrics["live_executed"] / 
                max(1, self.accuracy_metrics["paper_executed"])
            )
            
            # Track performance correlation
            accuracy_data = {
                "trade_symbol": trade.symbol,
                "paper_executed": paper_result.success,
                "live_executed": live_result.success if live_result else False,
                "execution_accuracy": execution_accuracy,
                "timestamp": datetime.utcnow()
            }
            
            return accuracy_data
            
        except Exception as e:
            self.logger.error(f"Accuracy metrics update failed: {e}")
            return {}
    
    async def _update_performance_tracking(self, trade: TradeProposal,
                                         paper_result: ExecutionResult,
                                         live_result: Optional[ExecutionResult]):
        """Update performance tracking for both paper and live trading."""
        try:
            # Update paper portfolio
            if paper_result.success:
                trade_value = trade.quantity * trade.price
                if trade.side.lower() == 'buy':
                    self.paper_portfolio["cash"] -= trade_value
                    current_position = self.paper_portfolio["positions"].get(trade.symbol, 0)
                    self.paper_portfolio["positions"][trade.symbol] = current_position + trade.quantity
                elif trade.side.lower() == 'sell':
                    self.paper_portfolio["cash"] += trade_value
                    current_position = self.paper_portfolio["positions"].get(trade.symbol, 0)
                    self.paper_portfolio["positions"][trade.symbol] = current_position - trade.quantity
            
            # Update live portfolio tracking
            if live_result and live_result.success:
                scaled_quantity = max(1, int(trade.quantity * self.live_scale_factor))
                trade_value = scaled_quantity * trade.price
                if trade.side.lower() == 'buy':
                    current_position = self.live_portfolio["positions"].get(trade.symbol, 0)
                    self.live_portfolio["positions"][trade.symbol] = current_position + scaled_quantity
                elif trade.side.lower() == 'sell':
                    current_position = self.live_portfolio["positions"].get(trade.symbol, 0)
                    self.live_portfolio["positions"][trade.symbol] = current_position - scaled_quantity
            
        except Exception as e:
            self.logger.error(f"Performance tracking update failed: {e}")
    
    def get_hybrid_status(self) -> Dict[str, Any]:
        """Get comprehensive status of hybrid trading."""
        return {
            "hybrid_mode_enabled": self.hybrid_mode_enabled,
            "live_trading_enabled": self.live_trading_enabled,
            "paper_tracking_enabled": self.paper_tracking_enabled,
            "live_scale_factor": self.live_scale_factor,
            "accuracy_metrics": self.accuracy_metrics,
            "paper_portfolio": self.paper_portfolio,
            "live_portfolio": self.live_portfolio,
            "performance_comparison": self._calculate_performance_comparison()
        }
    
    def _calculate_performance_comparison(self) -> Dict[str, Any]:
        """Calculate performance comparison between paper and live trading."""
        try:
            paper_total_value = (
                self.paper_portfolio["cash"] + 
                sum(pos * 100 for pos in self.paper_portfolio["positions"].values())  # Assume avg price 100
            )
            paper_return = (paper_total_value - 1000000.0) / 1000000.0 * 100
            
            # Live return calculation (scaled)
            live_return = self.live_portfolio["pnl"] / max(1, 100000) * 100  # Assume 1L live capital
            
            return {
                "paper_return_pct": paper_return,
                "live_return_pct": live_return,
                "correlation": self._calculate_correlation(),
                "execution_rate": (
                    self.accuracy_metrics["live_executed"] / 
                    max(1, self.accuracy_metrics["paper_executed"]) * 100
                )
            }
            
        except Exception as e:
            self.logger.error(f"Performance comparison calculation failed: {e}")
            return {}
    
    def _calculate_correlation(self) -> float:
        """Calculate correlation between paper and live performance."""
        # Simplified correlation calculation
        # In production, this would use historical returns
        try:
            if self.accuracy_metrics["total_signals"] > 10:
                return min(0.95, self.accuracy_metrics["live_executed"] / self.accuracy_metrics["paper_executed"])
            return 0.0
        except:
            return 0.0
    
    def set_live_scale_factor(self, scale_factor: float):
        """Set the scaling factor for live trades relative to paper trades."""
        if 0.01 <= scale_factor <= 1.0:
            self.live_scale_factor = scale_factor
            self.logger.info(f"Live trading scale factor set to {scale_factor:.2%}")
        else:
            self.logger.error("Scale factor must be between 0.01 (1%) and 1.0 (100%)")
    
    def enable_live_trading(self):
        """Enable live trading component of hybrid mode."""
        if self.config.has_upstox_keys():
            self.live_trading_enabled = True
            self.logger.info("🚀 Live trading component enabled")
        else:
            self.logger.error("Cannot enable live trading: Upstox API keys not configured")
    
    def disable_live_trading(self):
        """Disable live trading, keep paper trading for analysis."""
        self.live_trading_enabled = False
        self.hybrid_mode_enabled = False
        self.logger.info("📄 Live trading disabled, paper trading continues")
    
    async def shutdown(self):
        """Shutdown hybrid trading manager."""
        try:
            if self.paper_engine:
                await self.paper_engine.shutdown()
            
            if self.live_engine:
                await self.live_engine.shutdown()
            
            # Log final performance summary
            self.logger.info("📊 Final Hybrid Trading Performance:")
            self.logger.info(f"   Total Signals: {self.accuracy_metrics['total_signals']}")
            self.logger.info(f"   Paper Executed: {self.accuracy_metrics['paper_executed']}")
            self.logger.info(f"   Live Executed: {self.accuracy_metrics['live_executed']}")
            
            performance = self._calculate_performance_comparison()
            if performance:
                self.logger.info(f"   Paper Return: {performance.get('paper_return_pct', 0):.2f}%")
                self.logger.info(f"   Live Return: {performance.get('live_return_pct', 0):.2f}%")
                self.logger.info(f"   Execution Rate: {performance.get('execution_rate', 0):.1f}%")
            
            self.logger.info("Hybrid Trading Manager shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Hybrid trading shutdown error: {e}")
