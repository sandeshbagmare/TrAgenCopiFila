"""
Supervisor Agent - Signal Aggregation and Decision Making
=========================================================

This agent aggregates signals from all other agents and makes final trading decisions.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from config.trading_config import TradingConfig
from src.risk.risk_manager import TradeProposal

class SupervisorAgent:
    """Supervisor agent that aggregates signals and makes final decisions."""
    
    def __init__(self, config: TradingConfig, database_manager, risk_manager, 
                 execution_engine, agents: Dict[str, Any]):
        self.config = config
        self.database_manager = database_manager
        self.risk_manager = risk_manager
        self.execution_engine = execution_engine
        self.agents = agents
        self.logger = logging.getLogger(__name__)
        
        self.decision_count = 0
        self.executed_trades = 0
        
    async def initialize(self):
        """Initialize supervisor agent."""
        self.logger.info("✅ Supervisor Agent initialized")
    
    async def process_market_update(self):
        """Process market update and make trading decisions."""
        try:
            # Get current market data from data agent
            market_data = self.agents['data_agent'].market_data_cache
            
            if not market_data:
                return
            
            # Collect signals from all agents
            all_signals = await self._collect_signals(market_data)
            
            # Make trading decisions
            trading_decisions = await self._make_trading_decisions(all_signals)
            
            # Execute approved trades
            for decision in trading_decisions:
                if decision.get('execute', False):
                    await self._execute_trade_decision(decision)
            
        except Exception as e:
            self.logger.error(f"Market processing failed: {e}")
    
    async def _collect_signals(self, market_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Collect signals from all agents."""
        signals = {
            'technical': {},
            'ml': {},
            'timestamp': datetime.utcnow()
        }
        
        try:
            # Get technical signals
            if 'technical_agent' in self.agents:
                signals['technical'] = await self.agents['technical_agent'].generate_signals(market_data)
            
            # Get ML predictions
            if 'ml_agent' in self.agents:
                signals['ml'] = await self.agents['ml_agent'].generate_predictions(market_data)
            
        except Exception as e:
            self.logger.error(f"Signal collection failed: {e}")
        
        return signals
    
    async def _make_trading_decisions(self, signals: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Make trading decisions based on aggregated signals."""
        decisions = []
        
        try:
            # Simple decision logic for demo
            # In production, this would be much more sophisticated
            
            # Get symbols with signals
            symbols = set()
            if signals.get('technical'):
                symbols.update(signals['technical'].keys())
            if signals.get('ml'):
                symbols.update(signals['ml'].keys())
            
            for symbol in list(symbols)[:5]:  # Limit to 5 symbols for demo
                decision = await self._analyze_symbol_signals(symbol, signals)
                if decision:
                    decisions.append(decision)
            
        except Exception as e:
            self.logger.error(f"Decision making failed: {e}")
        
        return decisions
    
    async def _analyze_symbol_signals(self, symbol: str, signals: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Analyze signals for a specific symbol."""
        try:
            technical_signal = signals.get('technical', {}).get(symbol, {})
            ml_signal = signals.get('ml', {}).get(symbol, {})
            
            # Simple aggregation logic
            if technical_signal.get('signal') == 'buy' and ml_signal.get('prediction') == 'bullish':
                return {
                    'symbol': symbol,
                    'action': 'buy',
                    'quantity': 10,  # Demo quantity
                    'confidence': (technical_signal.get('confidence', 0) + ml_signal.get('confidence', 0)) / 2,
                    'execute': True,
                    'timestamp': datetime.utcnow()
                }
            
            return None
            
        except Exception as e:
            self.logger.error(f"Symbol analysis failed for {symbol}: {e}")
            return None
    
    async def _execute_trade_decision(self, decision: Dict[str, Any]):
        """Execute a trading decision through risk management."""
        try:
            # Create trade proposal
            trade_proposal = TradeProposal(
                symbol=decision['symbol'],
                side=decision['action'],
                quantity=decision['quantity'],
                price=100.0,  # Demo price
                order_type='market',
                timestamp=decision['timestamp'],
                confidence=decision['confidence'],
                source_agent='supervisor_agent'
            )
            
            # Submit to risk manager for approval
            risk_assessment = await self.risk_manager.evaluate_trade(trade_proposal)
            
            if risk_assessment.approved:
                # Execute through execution engine
                self.logger.info(f"Executing trade: {decision['symbol']} {decision['action']}")
                self.executed_trades += 1
            else:
                self.logger.warning(f"Trade vetoed: {decision['symbol']} - {risk_assessment.recommendation}")
            
            self.decision_count += 1
            
        except Exception as e:
            self.logger.error(f"Trade execution failed: {e}")
    
    async def shutdown(self):
        """Shutdown supervisor agent."""
        self.logger.info("Supervisor Agent shutdown complete")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get supervisor agent statistics."""
        return {
            'decision_count': self.decision_count,
            'executed_trades': self.executed_trades,
            'execution_rate': self.executed_trades / self.decision_count if self.decision_count > 0 else 0
        }
