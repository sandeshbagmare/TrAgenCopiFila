"""
Startup Checker - System Validation
===================================

This module performs comprehensive startup checks to ensure the system
can operate properly before initialization.
"""

import asyncio
import logging
import os
import sys
from typing import List, Dict, Any
from pathlib import Path

try:
    import yfinance as yf
    import pandas as pd
    import numpy as np
    import sklearn
    import lightgbm
    import xgboost
    REQUIRED_PACKAGES_AVAILABLE = True
except ImportError as e:
    REQUIRED_PACKAGES_AVAILABLE = False
    MISSING_PACKAGE = str(e)

from config.trading_config import TradingConfig

class StartupChecker:
    """Performs comprehensive system checks before startup."""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.check_results: Dict[str, Any] = {}
    
    async def perform_checks(self) -> bool:
        """Perform all startup checks."""
        print("🔍 Performing startup checks...")
        
        checks = [
            ("Python Version", self._check_python_version),
            ("Required Packages", self._check_packages),
            ("Configuration", self._check_configuration),
            ("File Permissions", self._check_file_permissions),
            ("Network Connectivity", self._check_network),
            ("Data Sources", self._check_data_sources),
            ("API Keys", self._check_api_keys),
        ]
        
        all_passed = True
        
        for check_name, check_func in checks:
            try:
                result = await check_func()
                self.check_results[check_name] = result
                
                if result["passed"]:
                    print(f"  ✅ {check_name}")
                else:
                    print(f"  ❌ {check_name}: {result['message']}")
                    all_passed = False
                    
            except Exception as e:
                print(f"  ❌ {check_name}: Error during check - {e}")
                self.check_results[check_name] = {"passed": False, "message": str(e)}
                all_passed = False
        
        if all_passed:
            print("✅ All startup checks passed!")
        else:
            print("❌ Some startup checks failed. Please review and fix issues.")
            self._print_recommendations()
        
        return all_passed
    
    async def _check_python_version(self) -> Dict[str, Any]:
        """Check Python version compatibility."""
        major, minor = sys.version_info[:2]
        
        if major >= 3 and minor >= 9:
            return {
                "passed": True,
                "message": f"Python {major}.{minor} - Compatible"
            }
        else:
            return {
                "passed": False,
                "message": f"Python {major}.{minor} - Requires Python 3.9+"
            }
    
    async def _check_packages(self) -> Dict[str, Any]:
        """Check required packages are installed."""
        if not REQUIRED_PACKAGES_AVAILABLE:
            return {
                "passed": False,
                "message": f"Missing required packages: {MISSING_PACKAGE}"
            }
        
        # Test package functionality
        try:
            # Test yfinance
            test_data = yf.download("AAPL", period="5d", progress=False)
            if test_data.empty:
                raise Exception("yfinance test failed")
            
            # Test ML packages
            from sklearn.ensemble import RandomForestClassifier
            from lightgbm import LGBMClassifier
            from xgboost import XGBClassifier
            
            return {
                "passed": True,
                "message": "All required packages available and functional"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "message": f"Package functionality test failed: {e}"
            }
    
    async def _check_configuration(self) -> Dict[str, Any]:
        """Check configuration validity."""
        issues = self.config.validate_config()
        
        if not issues:
            return {
                "passed": True,
                "message": "Configuration is valid"
            }
        else:
            return {
                "passed": False,
                "message": f"Configuration issues: {'; '.join(issues)}"
            }
    
    async def _check_file_permissions(self) -> Dict[str, Any]:
        """Check file system permissions."""
        try:
            # Check if we can create directories and files
            test_dir = Path("logs")
            test_dir.mkdir(exist_ok=True)
            
            test_file = test_dir / "test_permissions.txt"
            test_file.write_text("test")
            test_file.unlink()
            
            return {
                "passed": True,
                "message": "File system permissions OK"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "message": f"File permission error: {e}"
            }
    
    async def _check_network(self) -> Dict[str, Any]:
        """Check network connectivity."""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                # Test connection to Yahoo Finance
                async with session.get("https://finance.yahoo.com", timeout=10) as response:
                    if response.status == 200:
                        return {
                            "passed": True,
                            "message": "Network connectivity OK"
                        }
                    elif response.status == 429:
                        # Rate limited but connection works
                        return {
                            "passed": True,
                            "message": "Network connectivity OK (rate limited but functional)"
                        }
                    else:
                        return {
                            "passed": False,
                            "message": f"Network test failed with status {response.status}"
                        }
                        
        except Exception as e:
            return {
                "passed": False,
                "message": f"Network connectivity error: {e}"
            }
    
    async def _check_data_sources(self) -> Dict[str, Any]:
        """Check data source availability."""
        try:
            # Test Yahoo Finance (primary free source)
            import yfinance as yf
            test_ticker = yf.Ticker("RELIANCE.NS")
            info = test_ticker.info
            
            if info and "symbol" in info:
                available_sources = ["Yahoo Finance (Free)"]
                
                # Check optional sources
                if self.config.has_upstox_keys():
                    available_sources.append("Upstox (Premium)")
                
                return {
                    "passed": True,
                    "message": f"Data sources available: {', '.join(available_sources)}"
                }
            else:
                return {
                    "passed": False,
                    "message": "Yahoo Finance data test failed"
                }
                
        except Exception as e:
            return {
                "passed": False,
                "message": f"Data source test error: {e}"
            }
    
    async def _check_api_keys(self) -> Dict[str, Any]:
        """Check API key configuration."""
        messages = []
        warnings = []
        
        # Check Upstox keys (required for live trading)
        if self.config.has_upstox_keys():
            messages.append("Upstox API keys configured")
        else:
            warnings.append("Upstox API keys not configured (required for live trading)")
        
        # Check AI keys (optional)
        if self.config.has_ai_keys():
            messages.append("AI enhancement keys configured")
        else:
            warnings.append("AI enhancement keys not configured (optional)")
        
        # Determine if this is a failure
        if self.config.ACTIVE_TRADING_MODE == "live" and not self.config.has_upstox_keys():
            return {
                "passed": False,
                "message": "Upstox API keys required for live trading mode"
            }
        
        all_messages = messages + [f"⚠️ {w}" for w in warnings]
        return {
            "passed": True,
            "message": "; ".join(all_messages) if all_messages else "No API keys configured"
        }
    
    def _print_recommendations(self):
        """Print recommendations for fixing failed checks."""
        print("\n🔧 Recommendations:")
        
        for check_name, result in self.check_results.items():
            if not result["passed"]:
                if check_name == "Python Version":
                    print("  • Install Python 3.9 or higher")
                
                elif check_name == "Required Packages":
                    print("  • Run: pip install -r requirements.txt")
                
                elif check_name == "Configuration":
                    print("  • Review and fix configuration in .env file")
                    print("  • Copy .env.example to .env and update values")
                
                elif check_name == "File Permissions":
                    print("  • Ensure write permissions in the project directory")
                
                elif check_name == "Network Connectivity":
                    print("  • Check internet connection")
                    print("  • Verify firewall settings")
                
                elif check_name == "Data Sources":
                    print("  • Check internet connection to financial data providers")
                
                elif check_name == "API Keys":
                    print("  • Configure required API keys in .env file")
                    print("  • For live trading, Upstox API keys are mandatory")
        
        print("\n💡 Quick fixes:")
        print("  1. Copy .env.example to .env")
        print("  2. Add your Upstox API keys to .env")
        print("  3. Run: pip install -r requirements.txt")
        print("  4. Ensure stable internet connection")
    
    def get_check_results(self) -> Dict[str, Any]:
        """Get detailed check results."""
        return self.check_results
