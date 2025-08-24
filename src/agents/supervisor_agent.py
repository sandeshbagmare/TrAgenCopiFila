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
from src.agents.realm_manager import RealmManager
from src.agents.gemini_manager import GeminiManager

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
        self.realm_manager = RealmManager(config)
        self.gemini_manager = GeminiManager(config)
        
        self.decision_count = 0
        self.executed_trades = 0
        self.realm_strategies = []
        
    async def initialize(self):
        """Initialize supervisor agent."""
        self.realm_strategies = await self.realm_manager.get_strategies()
        self.logger.info(f"Loaded {len(self.realm_strategies)} strategies from Realm AI.")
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
            'realm': {},
            'gemini': {},
            'timestamp': datetime.utcnow()
        }
        
        try:
            # Get technical signals
            if 'technical_agent' in self.agents:
                signals['technical'] = await self.agents['technical_agent'].generate_signals(market_data)
            
            # Get ML predictions
            if 'ml_agent' in self.agents:
                signals['ml'] = await self.agents['ml_agent'].generate_predictions(market_data)

            # Get Realm strategies
            signals['realm'] = self.realm_strategies

            # Get Gemini insights
            for symbol in market_data.keys():
                signals['gemini'][symbol] = await self.gemini_manager.get_insights(symbol)
            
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
            realm_strategies = signals.get('realm', [])
            gemini_insight = signals.get('gemini', {}).get(symbol, {})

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

            # Check for Realm AI strategies
            for strategy in realm_strategies:
                if "Momentum" in strategy["name"] and technical_signal.get('signal') == 'buy':
                    return {
                        'symbol': symbol,
                        'action': 'buy',
                        'quantity': 10,
                        'confidence': 0.8, # Higher confidence for Realm strategies
                        'execute': True,
                        'timestamp': datetime.utcnow(),
                        'source': 'Realm AI'
                    }

            # Check for Gemini insights
            if gemini_insight and gemini_insight.get('sentiment') == 'bullish':
                return {
                    'symbol': symbol,
                    'action': 'buy',
                    'quantity': 10,
                    'confidence': gemini_insight.get('confidence', 0.75),
                    'execute': True,
                    'timestamp': datetime.utcnow(),
                    'source': 'Gemini AI'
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
