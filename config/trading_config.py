"""
Trading System Configuration
============================

Central configuration for the AI Trading System.
All system parameters are defined here.
"""

import os
from typing import Dict, List
from dataclasses import dataclass, field
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

@dataclass
class TradingConfig:
    """Main configuration class for the trading system."""
    
    # API Keys (Required)
    UPSTOX_API_KEY: str = os.getenv("UPSTOX_API_KEY", "")
    UPSTOX_API_SECRET: str = os.getenv("UPSTOX_API_SECRET", "")
    
    # AI Enhancement (Optional)
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_RATE_LIMIT: int = int(os.getenv("GEMINI_RATE_LIMIT", "60")) # Requests per minute
    AZURE_OPENAI_KEY: str = os.getenv("AZURE_OPENAI_KEY", "")
    AZURE_OPENAI_ENDPOINT: str = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    
    # Database Configuration
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///trading.db")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Trading Configuration
    TRADING_MODES: List[str] = field(default_factory=lambda: ["intraday", "futures", "options", "stocks"])
    ACTIVE_TRADING_MODE: str = os.getenv("ACTIVE_TRADING_MODE", "stocks")
    AUTO_START_TRADING: bool = os.getenv("AUTO_START_TRADING", "false").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Intraday Trading Parameters
    INTRADAY_LEVERAGE: int = int(os.getenv("INTRADAY_LEVERAGE", "5"))
    INTRADAY_SQUARE_OFF_TIME: str = os.getenv("INTRADAY_SQUARE_OFF_TIME", "15:15")
    
    # Risk Management (MANDATORY)
    MAX_RISK_PER_TRADE: float = float(os.getenv("MAX_RISK_PER_TRADE", "0.005"))  # 0.5%
    DAILY_LOSS_CAP: float = float(os.getenv("DAILY_LOSS_CAP", "0.03"))  # 3%
    MAX_POSITION_SIZE: float = float(os.getenv("MAX_POSITION_SIZE", "0.05"))  # 5%
    MAX_CORRELATION: float = 0.7  # Position correlation limit
    STOP_LOSS_PCT: float = 0.02  # 2% stop loss
    MAX_SECTOR_EXPOSURE: float = 0.20  # 20% max per sector
    VOLATILITY_THRESHOLD: float = 0.05  # 5% volatility circuit breaker
    MAX_DRAWDOWN: float = 0.10  # 10% max drawdown limit
    
    # ML Configuration
    AUTO_TRAIN_ON_STARTUP: bool = os.getenv("AUTO_TRAIN_ON_STARTUP", "true").lower() == "true"
    RETRAIN_INTERVAL_HOURS: int = int(os.getenv("RETRAIN_INTERVAL_HOURS", "24"))
    MIN_ACCURACY_THRESHOLD: float = float(os.getenv("MIN_ACCURACY_THRESHOLD", "0.55"))
    MIN_TRAINING_SAMPLES: int = 10000
    
    # Trading Hours (IST)
    TRADING_HOURS_START: str = "09:15"
    TRADING_HOURS_END: str = "15:30"
    
    # Performance Requirements
    MAX_DECISION_LATENCY_MS: int = 100  # 100ms max decision latency
    MAX_CONCURRENT_SYMBOLS: int = 1000
    TARGET_UPTIME: float = 0.999  # 99.9% uptime
    MAX_MEMORY_GB: float = 4.0  # 4GB max memory usage
    
    # Data Sources
    YAHOO_FINANCE_ENABLED: bool = True  # Free source (always enabled)
    UPSTOX_DATA_ENABLED: bool = bool(UPSTOX_API_KEY)  # Premium source
    FINNHUB_ENABLED: bool = bool(os.getenv("FINNHUB_API_KEY"))  # Optional
    ALPHA_VANTAGE_ENABLED: bool = bool(os.getenv("ALPHA_VANTAGE_API_KEY"))  # Optional
    
    # Trading Universe (Configurable)
    TRADING_UNIVERSE_STOCKS: List[str] = field(default_factory=lambda: [
        "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "HINDUNILVR.NS",
        "HDFC.NS", "ICICIBANK.NS", "KOTAKBANK.NS", "BHARTIARTL.NS", "ITC.NS",
        "SBIN.NS", "BAJFINANCE.NS", "LICI.NS", "ASIANPAINT.NS", "MARUTI.NS",
        "LT.NS", "AXISBANK.NS", "SUNPHARMA.NS", "TITAN.NS", "ULTRACEMCO.NS",
        "NESTLEIND.NS", "WIPRO.NS", "DMART.NS", "BAJAJFINSV.NS", "M&M.NS",
        "NTPC.NS", "HCLTECH.NS", "POWERGRID.NS", "TATAMOTORS.NS", "TECHM.NS",
        "ONGC.NS", "JSWSTEEL.NS", "TATASTEEL.NS", "COALINDIA.NS", "GRASIM.NS",
        "HINDALCO.NS", "INDUSINDBK.NS", "BRITANNIA.NS", "CIPLA.NS", "EICHERMOT.NS",
        "HEROMOTOCO.NS", "BPCL.NS", "DRREDDY.NS", "APOLLOHOSP.NS", "IOC.NS",
        "DIVISLAB.NS", "ADANIENT.NS", "BAJAJ-AUTO.NS", "TATACONSUM.NS", "SBILIFE.NS"
    ])
    TRADING_UNIVERSE_FUTURES: List[str] = field(default_factory=lambda: ["NIFTY24FEBFUT", "BANKNIFTY24FEBFUT"])
    TRADING_UNIVERSE_OPTIONS: List[str] = field(default_factory=lambda: ["NIFTY24FEB22500CE", "NIFTY24FEB22500PE"])
    
    # Feature Engineering
    TECHNICAL_INDICATORS: List[str] = field(default_factory=lambda: [
        "sma_5", "sma_10", "sma_20", "sma_50", "sma_200",
        "ema_5", "ema_10", "ema_20", "ema_50", "ema_200", 
        "rsi_14", "rsi_21", "macd", "macd_signal", "macd_hist",
        "bb_upper", "bb_middle", "bb_lower", "bb_width", "bb_position",
        "atr_14", "cci_14", "williams_r", "stoch_k", "stoch_d",
        "adx_14", "di_plus", "di_minus", "obv", "cmf",
        "mfi_14", "tsi", "ultimate_oscillator", "kama", "ppo"
    ])
    
    # Monitoring
    ENABLE_PROMETHEUS: bool = os.getenv("ENABLE_PROMETHEUS", "true").lower() == "true"
    ENABLE_ALERTS: bool = os.getenv("ENABLE_ALERTS", "true").lower() == "true"
    ALERT_EMAIL: str = os.getenv("ALERT_EMAIL", "")
    
    # API Configuration
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DASHBOARD_PORT: int = 8501
    
    def has_upstox_keys(self) -> bool:
        """Check if Upstox API keys are configured."""
        return bool(self.UPSTOX_API_KEY and self.UPSTOX_API_SECRET)
    
    def has_ai_keys(self) -> bool:
        """Check if AI API keys are configured."""
        return bool(self.GEMINI_API_KEY or self.AZURE_OPENAI_KEY)
    
    def get_active_data_sources(self) -> List[str]:
        """Get list of active data sources."""
        sources = ["yahoo_finance"]  # Always available
        
        if self.has_upstox_keys():
            sources.append("upstox")
        
        if os.getenv("FINNHUB_API_KEY"):
            sources.append("finnhub")
            
        if os.getenv("ALPHA_VANTAGE_API_KEY"):
            sources.append("alpha_vantage")
        
        return sources
    
    def validate_config(self) -> List[str]:
        """Validate configuration and return list of issues."""
        issues = []
        
        # Check required API keys for live trading
        if self.ACTIVE_TRADING_MODE == "live" and not self.has_upstox_keys():
            issues.append("Upstox API keys required for live trading")
        
        # Check risk parameters
        if self.MAX_RISK_PER_TRADE <= 0 or self.MAX_RISK_PER_TRADE > 0.1:
            issues.append("MAX_RISK_PER_TRADE must be between 0 and 0.1 (10%)")
        
        if self.DAILY_LOSS_CAP <= 0 or self.DAILY_LOSS_CAP > 0.2:
            issues.append("DAILY_LOSS_CAP must be between 0 and 0.2 (20%)")
        
        # Check ML parameters
        if self.MIN_ACCURACY_THRESHOLD < 0.5 or self.MIN_ACCURACY_THRESHOLD > 1.0:
            issues.append("MIN_ACCURACY_THRESHOLD must be between 0.5 and 1.0")
        
        return issues
