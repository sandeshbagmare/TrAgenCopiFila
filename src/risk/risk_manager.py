"""
Risk Manager - Ultimate Veto Power
==================================

This module implements the risk management system with ULTIMATE VETO POWER
over all trading decisions. No trade can execute without risk manager approval.

CRITICAL: This component has the highest priority in the system.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

import pandas as pd
import numpy as np

from config.trading_config import TradingConfig

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"

@dataclass
class TradeProposal:
    """Trade proposal for risk evaluation."""
    symbol: str
    side: str  # 'buy' or 'sell'
    quantity: int
    price: float
    order_type: str  # 'market', 'limit', 'stop'
    timestamp: datetime
    confidence: float
    source_agent: str
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None

@dataclass
class RiskAssessment:
    """Risk assessment result."""
    approved: bool
    risk_level: RiskLevel
    risk_score: float
    violated_rules: List[str]
    recommendation: str
    max_position_size: int
    comments: List[str]

class RiskManager:
    """
    Risk Manager with Ultimate Veto Power
    
    This class has the authority to VETO any trading decision.
    ALL trades must pass through this system.
    """
    
    def __init__(self, config: TradingConfig, database_manager):
        self.config = config
        self.database_manager = database_manager
        self.logger = logging.getLogger(__name__)
        
        # Risk limits (MANDATORY)
        self.max_risk_per_trade = config.MAX_RISK_PER_TRADE
        self.daily_loss_cap = config.DAILY_LOSS_CAP
        self.max_position_size = config.MAX_POSITION_SIZE
        self.max_correlation = config.MAX_CORRELATION
        self.stop_loss_pct = config.STOP_LOSS_PCT
        self.max_sector_exposure = config.MAX_SECTOR_EXPOSURE
        self.volatility_threshold = config.VOLATILITY_THRESHOLD
        self.max_drawdown = config.MAX_DRAWDOWN
        
        # Current state
        self.current_positions: Dict[str, Any] = {}
        self.daily_pnl: float = 0.0
        self.total_portfolio_value: float = 1000000.0  # Default 10L portfolio
        self.trading_halted: bool = False
        self.halt_reason: str = ""
        
        # Circuit breaker state
        self.last_market_check: Optional[datetime] = None
        self.market_volatility: float = 0.0
        self.extreme_conditions: bool = False
        
        # Veto statistics
        self.veto_count: int = 0
        self.total_evaluations: int = 0
        self.veto_reasons: Dict[str, int] = {}
        
        self.logger.info("🛡️ Risk Manager initialized with ULTIMATE VETO POWER")
    
    async def initialize(self):
        """Initialize risk manager."""
        try:
            await self._load_current_positions()
            await self._calculate_daily_pnl()
            self.logger.info("✅ Risk Manager initialized successfully")
        except Exception as e:
            self.logger.error(f"Risk Manager initialization failed: {e}")
            raise
    
    async def _check_intraday_rules(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check intraday trading rules."""
        try:
            if self.config.ACTIVE_TRADING_MODE == "intraday":
                now = datetime.now().time()
                square_off_time = datetime.strptime(self.config.INTRADAY_SQUARE_OFF_TIME, "%H:%M").time()

                if now >= square_off_time:
                    return {
                        "passed": False,
                        "rules": ["INTRADAY_SQUARE_OFF"],
                        "risk_score": 1.0,
                        "comments": [f"Intraday square-off time has passed"]
                    }
            return {"passed": True, "rules": [], "risk_score": 0.0, "comments": []}
        except Exception as e:
            return {
                "passed": False,
                "rules": ["INTRADAY_RULE_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Intraday rule check error: {e}"]
            }

    async def evaluate_trade(self, trade_proposal: TradeProposal) -> RiskAssessment:
        """
        CRITICAL METHOD: Evaluate trade proposal with VETO power.
        
        This method has ULTIMATE AUTHORITY to approve or reject trades.
        ALL trading decisions must pass through this method.
        """
        self.total_evaluations += 1
        
        try:
            self.logger.info(f"🔍 Evaluating trade: {trade_proposal.symbol} "
                           f"{trade_proposal.side} {trade_proposal.quantity}")
            
            # Pre-flight checks
            if self.trading_halted:
                return self._create_veto_assessment(
                    trade_proposal, 
                    f"Trading halted: {self.halt_reason}",
                    ["TRADING_HALTED"]
                )
            
            # Market condition checks
            market_risk = await self._check_market_conditions()
            if market_risk["halt_trading"]:
                await self.halt_trading(market_risk["reason"])
                return self._create_veto_assessment(
                    trade_proposal,
                    f"Market conditions too risky: {market_risk['reason']}",
                    ["EXTREME_MARKET_CONDITIONS"]
                )
            
            # Execute all risk rules
            violated_rules = []
            risk_scores = []
            comments = []
            
            # Rule 1: Intraday rules check
            intraday_result = await self._check_intraday_rules(trade_proposal)
            if not intraday_result["passed"]:
                violated_rules.extend(intraday_result["rules"])
            risk_scores.append(intraday_result["risk_score"])
            comments.extend(intraday_result["comments"])

            # Rule 2: Position sizing check
            position_result = await self._check_position_sizing(trade_proposal)
            if not position_result["passed"]:
                violated_rules.extend(position_result["rules"])
            risk_scores.append(position_result["risk_score"])
            comments.extend(position_result["comments"])
            
            # Rule 2: Daily loss limit check
            loss_result = await self._check_daily_loss_limit(trade_proposal)
            if not loss_result["passed"]:
                violated_rules.extend(loss_result["rules"])
            risk_scores.append(loss_result["risk_score"])
            comments.extend(loss_result["comments"])
            
            # Rule 3: Correlation limits check
            correlation_result = await self._check_correlation_limits(trade_proposal)
            if not correlation_result["passed"]:
                violated_rules.extend(correlation_result["rules"])
            risk_scores.append(correlation_result["risk_score"])
            comments.extend(correlation_result["comments"])
            
            # Rule 4: Volatility conditions check
            volatility_result = await self._check_volatility_conditions(trade_proposal)
            if not volatility_result["passed"]:
                violated_rules.extend(volatility_result["rules"])
            risk_scores.append(volatility_result["risk_score"])
            comments.extend(volatility_result["comments"])
            
            # Rule 5: Portfolio concentration check
            concentration_result = await self._check_portfolio_concentration(trade_proposal)
            if not concentration_result["passed"]:
                violated_rules.extend(concentration_result["rules"])
            risk_scores.append(concentration_result["risk_score"])
            comments.extend(concentration_result["comments"])
            
            # Rule 6: Drawdown check
            drawdown_result = await self._check_drawdown_limits(trade_proposal)
            if not drawdown_result["passed"]:
                violated_rules.extend(drawdown_result["rules"])
            risk_scores.append(drawdown_result["risk_score"])
            comments.extend(drawdown_result["comments"])
            
            # Calculate overall risk assessment
            overall_risk_score = np.mean(risk_scores) if risk_scores else 0.0
            risk_level = self._determine_risk_level(overall_risk_score)
            
            # VETO DECISION: ALL rules must pass
            if violated_rules:
                self.veto_count += 1
                for rule in violated_rules:
                    self.veto_reasons[rule] = self.veto_reasons.get(rule, 0) + 1
                
                await self._log_veto(trade_proposal, violated_rules, risk_level)
                
                return RiskAssessment(
                    approved=False,
                    risk_level=risk_level,
                    risk_score=overall_risk_score,
                    violated_rules=violated_rules,
                    recommendation="TRADE VETOED - Risk rules violated",
                    max_position_size=0,
                    comments=comments
                )
            
            # Calculate recommended position size
            max_safe_size = await self._calculate_max_position_size(trade_proposal)
            recommended_size = min(trade_proposal.quantity, max_safe_size)
            
            # APPROVAL with conditions
            self.logger.info(f"✅ Trade APPROVED: {trade_proposal.symbol} "
                           f"(recommended size: {recommended_size})")
            
            return RiskAssessment(
                approved=True,
                risk_level=risk_level,
                risk_score=overall_risk_score,
                violated_rules=[],
                recommendation=f"APPROVED - Recommended size: {recommended_size}",
                max_position_size=recommended_size,
                comments=comments
            )
            
        except Exception as e:
            self.logger.error(f"Error in risk evaluation: {e}")
            # In case of error, VETO the trade for safety
            return self._create_veto_assessment(
                trade_proposal,
                f"Risk evaluation error: {e}",
                ["SYSTEM_ERROR"]
            )
    
    async def _check_market_conditions(self) -> Dict[str, Any]:
        """Check overall market conditions for circuit breakers."""
        try:
            # Simple market check - in production, this would be more sophisticated
            now = datetime.utcnow()
            
            # For now, return safe conditions
            # TODO: Implement real market volatility checks
            return {
                "halt_trading": False,
                "reason": "",
                "volatility": 0.02,
                "market_stress": False
            }
            
        except Exception as e:
            self.logger.error(f"Market condition check failed: {e}")
            return {
                "halt_trading": True,
                "reason": f"Market check error: {e}",
                "volatility": 1.0,
                "market_stress": True
            }
    
    async def _check_position_sizing(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check position sizing limits."""
        try:
            position_value = trade.quantity * trade.price
            portfolio_percentage = position_value / self.total_portfolio_value
            
            risk_score = min(portfolio_percentage / self.max_position_size, 1.0)
            
            if portfolio_percentage > self.max_position_size:
                return {
                    "passed": False,
                    "rules": ["MAX_POSITION_SIZE"],
                    "risk_score": risk_score,
                    "comments": [f"Position size {portfolio_percentage:.2%} exceeds limit {self.max_position_size:.2%}"]
                }
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": risk_score,
                "comments": [f"Position size {portfolio_percentage:.2%} within limits"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["POSITION_SIZE_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Position sizing check error: {e}"]
            }
    
    async def _check_daily_loss_limit(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check daily loss limits."""
        try:
            daily_loss_pct = abs(self.daily_pnl) / self.total_portfolio_value
            risk_score = daily_loss_pct / self.daily_loss_cap
            
            if self.daily_pnl < 0 and daily_loss_pct >= self.daily_loss_cap:
                return {
                    "passed": False,
                    "rules": ["DAILY_LOSS_CAP"],
                    "risk_score": risk_score,
                    "comments": [f"Daily loss {daily_loss_pct:.2%} exceeds cap {self.daily_loss_cap:.2%}"]
                }
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": risk_score,
                "comments": [f"Daily P&L: {self.daily_pnl:.2f} ({daily_loss_pct:.2%})"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["DAILY_LOSS_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Daily loss check error: {e}"]
            }
    
    async def _check_correlation_limits(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check portfolio correlation limits."""
        try:
            # Simplified correlation check
            # In production, this would calculate actual correlations
            
            if len(self.current_positions) > 10:  # Too many positions
                return {
                    "passed": False,
                    "rules": ["MAX_POSITIONS"],
                    "risk_score": 0.8,
                    "comments": ["Too many open positions - correlation risk"]
                }
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": 0.2,
                "comments": ["Correlation within acceptable limits"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["CORRELATION_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Correlation check error: {e}"]
            }
    
    async def _check_volatility_conditions(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check volatility conditions."""
        try:
            # Simplified volatility check
            # In production, this would use real volatility data
            
            if self.market_volatility > self.volatility_threshold:
                return {
                    "passed": False,
                    "rules": ["HIGH_VOLATILITY"],
                    "risk_score": 0.9,
                    "comments": [f"Market volatility {self.market_volatility:.2%} too high"]
                }
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": 0.3,
                "comments": ["Volatility within acceptable range"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["VOLATILITY_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Volatility check error: {e}"]
            }
    
    async def _check_portfolio_concentration(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check portfolio concentration limits."""
        try:
            # Check sector exposure (simplified)
            # In production, this would use real sector data
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": 0.2,
                "comments": ["Portfolio concentration within limits"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["CONCENTRATION_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Concentration check error: {e}"]
            }
    
    async def _check_drawdown_limits(self, trade: TradeProposal) -> Dict[str, Any]:
        """Check maximum drawdown limits."""
        try:
            # Simplified drawdown check
            current_drawdown = max(0, -self.daily_pnl / self.total_portfolio_value)
            
            if current_drawdown > self.max_drawdown:
                return {
                    "passed": False,
                    "rules": ["MAX_DRAWDOWN"],
                    "risk_score": 1.0,
                    "comments": [f"Drawdown {current_drawdown:.2%} exceeds limit {self.max_drawdown:.2%}"]
                }
            
            return {
                "passed": True,
                "rules": [],
                "risk_score": current_drawdown / self.max_drawdown,
                "comments": [f"Drawdown {current_drawdown:.2%} within limits"]
            }
            
        except Exception as e:
            return {
                "passed": False,
                "rules": ["DRAWDOWN_ERROR"],
                "risk_score": 1.0,
                "comments": [f"Drawdown check error: {e}"]
            }
    
    async def _calculate_max_position_size(self, trade: TradeProposal) -> int:
        """Calculate maximum safe position size."""
        try:
            max_value = self.total_portfolio_value * self.max_position_size
            max_quantity = int(max_value / trade.price)
            
            # Additional risk-based adjustments
            risk_multiplier = 1.0
            
            # Reduce size for high volatility
            if self.market_volatility > 0.03:
                risk_multiplier *= 0.5
            
            # Reduce size if daily losses
            if self.daily_pnl < 0:
                risk_multiplier *= 0.7
            
            return int(max_quantity * risk_multiplier)
            
        except Exception as e:
            self.logger.error(f"Position size calculation error: {e}")
            return 0
    
    def _determine_risk_level(self, risk_score: float) -> RiskLevel:
        """Determine risk level based on score."""
        if risk_score >= 0.8:
            return RiskLevel.EXTREME
        elif risk_score >= 0.6:
            return RiskLevel.HIGH
        elif risk_score >= 0.3:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW
    
    def _create_veto_assessment(self, trade: TradeProposal, reason: str, 
                               rules: List[str]) -> RiskAssessment:
        """Create a veto assessment."""
        return RiskAssessment(
            approved=False,
            risk_level=RiskLevel.EXTREME,
            risk_score=1.0,
            violated_rules=rules,
            recommendation=f"TRADE VETOED: {reason}",
            max_position_size=0,
            comments=[reason]
        )
    
    async def _log_veto(self, trade: TradeProposal, violated_rules: List[str], 
                       risk_level: RiskLevel):
        """Log veto decision for audit trail."""
        veto_record = {
            "timestamp": datetime.utcnow(),
            "symbol": trade.symbol,
            "side": trade.side,
            "quantity": trade.quantity,
            "price": trade.price,
            "violated_rules": violated_rules,
            "risk_level": risk_level.value,
            "source_agent": trade.source_agent
        }
        
        self.logger.warning(f"🚫 TRADE VETOED: {trade.symbol} - Rules: {violated_rules}")
        
        # Store in database for audit
        try:
            # TODO: Implement database storage
            pass
        except Exception as e:
            self.logger.error(f"Failed to log veto: {e}")
    
    async def halt_trading(self, reason: str):
        """Emergency halt all trading."""
        self.trading_halted = True
        self.halt_reason = reason
        self.logger.critical(f"🛑 TRADING HALTED: {reason}")
        
        # Send alerts
        # TODO: Implement alerting system
    
    async def resume_trading(self, reason: str):
        """Resume trading after halt."""
        self.trading_halted = False
        self.halt_reason = ""
        self.logger.info(f"✅ TRADING RESUMED: {reason}")
    
    async def _load_current_positions(self):
        """Load current portfolio positions."""
        try:
            # TODO: Load from database
            self.current_positions = {}
        except Exception as e:
            self.logger.error(f"Failed to load positions: {e}")
    
    async def _calculate_daily_pnl(self):
        """Calculate current daily P&L."""
        try:
            # TODO: Calculate from database
            self.daily_pnl = 0.0
        except Exception as e:
            self.logger.error(f"Failed to calculate P&L: {e}")
    
    def get_risk_statistics(self) -> Dict[str, Any]:
        """Get risk management statistics."""
        veto_rate = self.veto_count / self.total_evaluations if self.total_evaluations > 0 else 0.0
        
        return {
            "total_evaluations": self.total_evaluations,
            "veto_count": self.veto_count,
            "veto_rate": veto_rate,
            "veto_reasons": self.veto_reasons,
            "trading_halted": self.trading_halted,
            "halt_reason": self.halt_reason,
            "daily_pnl": self.daily_pnl,
            "current_positions": len(self.current_positions),
            "portfolio_value": self.total_portfolio_value
        }
