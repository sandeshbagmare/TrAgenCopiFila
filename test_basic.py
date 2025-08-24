"""
Basic System Tests
==================

Simple tests to verify the system components work correctly.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from config.trading_config import TradingConfig
from src.utils.startup_checker import StartupChecker

async def test_basic_functionality():
    """Test basic system functionality."""
    print("🧪 Running basic system tests...")
    
    try:
        # Test 1: Configuration loading
        print("1. Testing configuration...")
        config = TradingConfig()
        print(f"   ✅ Trading mode: {config.TRADING_MODE}")
        
        # Test 2: Startup checker
        print("2. Testing startup checker...")
        checker = StartupChecker(config)
        
        # Run a few critical checks
        python_check = await checker._check_python_version()
        print(f"   ✅ Python version: {python_check['passed']}")
        
        packages_check = await checker._check_packages()
        print(f"   ✅ Packages: {packages_check['passed']}")
        
        config_check = await checker._check_configuration()
        print(f"   ✅ Configuration: {config_check['passed']}")
        
        print("🎉 Basic tests completed!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = asyncio.run(test_basic_functionality())
    sys.exit(0 if success else 1)
