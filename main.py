#!/usr/bin/env python3
"""
AI Trading System - Main Entry Point
====================================

This is the main entry point for the AI Trading System.
It automatically sets up the entire system with minimal user intervention.

Features:
- Automatic ML model training on startup
- Risk management with veto power
- Multi-agent architecture
- Real-time trading with Upstox integration
- Comprehensive monitoring and alerting

Usage:
    python main.py

The system will automatically:
1. Load configuration
2. Initialize all agents
3. Download and prepare data
4. Train ML models
5. Start trading (paper mode by default)
6. Launch monitoring dashboard
"""

import asyncio
import logging
import sys
import os
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from config.trading_config import TradingConfig
from src.core.system_manager import SystemManager
from src.utils.logger import setup_logging
from src.utils.startup_checker import StartupChecker

async def main():
    """Main entry point for the AI Trading System."""
    
    print("🤖 AI Trading System Starting...")
    print("=" * 50)
    
    try:
        # Setup logging
        setup_logging()
        logger = logging.getLogger(__name__)
        
        # Load configuration
        config = TradingConfig()
        logger.info("Configuration loaded successfully")
        
        # Perform startup checks
        startup_checker = StartupChecker(config)
        if not await startup_checker.perform_checks():
            logger.error("Startup checks failed. Please check configuration.")
            return False
        
        print("✅ Startup checks passed")
        
        # Initialize system manager
        system_manager = SystemManager(config)
        
        # Start the system
        print("🚀 Initializing AI Trading System...")
        success = await system_manager.start_system()
        
        if success:
            print("✅ AI Trading System started successfully!")
            print(f"🌐 Dashboard: http://localhost:8501")
            print(f"📊 API: http://localhost:8000")
            print(f"📈 Trading Mode: {config.ACTIVE_TRADING_MODE}")
            print("=" * 50)
            
            # Keep system running
            try:
                await system_manager.run_forever()
            except KeyboardInterrupt:
                print("\n🛑 Shutdown requested by user")
                await system_manager.shutdown()
                
        else:
            print("❌ Failed to start AI Trading System")
            return False
            
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        logging.error(f"Fatal error in main: {e}", exc_info=True)
        return False
    
    return True

if __name__ == "__main__":
    # Set event loop policy for Windows
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    
    # Run the system
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
