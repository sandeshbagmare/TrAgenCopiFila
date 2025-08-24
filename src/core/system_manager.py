"""
System Manager - Core Orchestrator
==================================

This module manages the entire AI trading system lifecycle.
It coordinates all agents, handles startup/shutdown, and ensures proper operation.
"""

import asyncio
import logging
import signal
from typing import Dict, Optional, Any
from datetime import datetime

from config.trading_config import TradingConfig
from src.agents.supervisor_agent import SupervisorAgent
from src.agents.data_agent import DataAgent
from src.agents.technical_agent import TechnicalAgent
from src.agents.ml_agent import MLAgent
from src.risk.risk_manager import RiskManager
from src.execution.execution_engine import ExecutionEngine
from src.execution.hybrid_trading_manager import HybridTradingManager
from src.execution.hybrid_trading_manager import HybridTradingManager
from src.ml.automated_trainer import AutomatedTrainer
from src.utils.database_manager import DatabaseManager
from src.utils.performance_monitor import PerformanceMonitor
from src.api.trading_api import TradingAPI
from src.dashboard.dashboard_manager import DashboardManager

class SystemManager:
    """Main system manager that orchestrates all components."""
    
    def __init__(self, config: TradingConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.is_running = False
        self.shutdown_event = asyncio.Event()
        
        # Core components
        self.database_manager: Optional[DatabaseManager] = None
        self.performance_monitor: Optional[PerformanceMonitor] = None
        self.risk_manager: Optional[RiskManager] = None
        self.execution_engine: Optional[ExecutionEngine] = None
        self.hybrid_trading_manager: Optional[HybridTradingManager] = None
        self.hybrid_trading_manager: Optional[HybridTradingManager] = None
        self.automated_trainer: Optional[AutomatedTrainer] = None
        
        # Agents
        self.data_agent: Optional[DataAgent] = None
        self.technical_agent: Optional[TechnicalAgent] = None
        self.ml_agent: Optional[MLAgent] = None
        self.supervisor_agent: Optional[SupervisorAgent] = None
        
        # API and Dashboard
        self.trading_api: Optional[TradingAPI] = None
        self.dashboard_manager: Optional[DashboardManager] = None
        
        # Performance tracking
        self.startup_time: Optional[datetime] = None
        self.component_status: Dict[str, bool] = {}
        
    async def start_system(self) -> bool:
        """Start the entire trading system."""
        try:
            self.startup_time = datetime.utcnow()
            self.logger.info("Starting AI Trading System...")
            
            # Step 1: Initialize database
            if not await self._initialize_database():
                return False
            
            # Step 2: Initialize core components
            if not await self._initialize_core_components():
                return False
            
            # Step 3: Initialize agents
            if not await self._initialize_agents():
                return False
            
            # Step 4: Automatic ML training
            if self.config.AUTO_TRAIN_ON_STARTUP:
                if not await self._perform_ml_training():
                    self.logger.warning("ML training failed, continuing with cached models")
            
            # Step 5: Start monitoring and APIs
            if not await self._start_services():
                return False
            
            # Step 6: Setup signal handlers
            self._setup_signal_handlers()
            
            self.is_running = True
            startup_duration = (datetime.utcnow() - self.startup_time).total_seconds()
            self.logger.info(f"AI Trading System started successfully in {startup_duration:.2f}s")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start system: {e}", exc_info=True)
            await self.shutdown()
            return False
    
    async def _initialize_database(self) -> bool:
        """Initialize database connection and schema."""
        try:
            self.logger.info("Initializing database...")
            self.database_manager = DatabaseManager(self.config)
            await self.database_manager.initialize()
            self.component_status["database"] = True
            self.logger.info("✅ Database initialized")
            return True
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            return False
    
    async def _initialize_core_components(self) -> bool:
        """Initialize core system components."""
        try:
            self.logger.info("Initializing core components...")
            
            # Performance monitor
            self.performance_monitor = PerformanceMonitor(self.config)
            await self.performance_monitor.start()
            self.component_status["performance_monitor"] = True
            
            # Risk manager (CRITICAL - must have veto power)
            self.risk_manager = RiskManager(self.config, self.database_manager)
            await self.risk_manager.initialize()
            self.component_status["risk_manager"] = True
            
            # Execution engine
            if self.config.ACTIVE_TRADING_MODE == "hybrid":
                # Use hybrid trading manager for simultaneous paper + live trading
                self.hybrid_trading_manager = HybridTradingManager(
                    self.config,
                    self.database_manager,
                    self.risk_manager
                )
                await self.hybrid_trading_manager.initialize()
                self.component_status["hybrid_trading_manager"] = True
                self.execution_engine = self.hybrid_trading_manager  # Use hybrid as execution engine
            else:
                # Use standard execution engine
                self.execution_engine = ExecutionEngine(
                    self.config, 
                    self.database_manager,
                    self.risk_manager
                )
                await self.execution_engine.initialize()
                self.component_status["execution_engine"] = True
            
            # Automated trainer
            self.automated_trainer = AutomatedTrainer(
                self.config,
                self.database_manager
            )
            self.component_status["automated_trainer"] = True
            
            self.logger.info("✅ Core components initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Core component initialization failed: {e}")
            return False
    
    async def _initialize_agents(self) -> bool:
        """Initialize all trading agents."""
        try:
            self.logger.info("Initializing trading agents...")
            
            # Data agent (data ingestion with failover)
            self.data_agent = DataAgent(self.config, self.database_manager)
            await self.data_agent.initialize()
            self.component_status["data_agent"] = True
            
            # Technical agent (classical analysis)
            self.technical_agent = TechnicalAgent(self.config, self.database_manager)
            await self.technical_agent.initialize()
            self.component_status["technical_agent"] = True
            
            # ML agent (machine learning predictions)
            self.ml_agent = MLAgent(
                self.config, 
                self.database_manager,
                self.automated_trainer
            )
            await self.ml_agent.initialize()
            self.component_status["ml_agent"] = True
            
            # Supervisor agent (signal aggregation and decisions)
            self.supervisor_agent = SupervisorAgent(
                self.config,
                self.database_manager,
                self.risk_manager,
                self.execution_engine,
                {
                    "data_agent": self.data_agent,
                    "technical_agent": self.technical_agent,
                    "ml_agent": self.ml_agent
                }
            )
            await self.supervisor_agent.initialize()
            self.component_status["supervisor_agent"] = True
            
            self.logger.info("✅ Trading agents initialized")
            return True
            
        except Exception as e:
            self.logger.error(f"Agent initialization failed: {e}")
            return False
    
    async def _perform_ml_training(self) -> bool:
        """Perform automatic ML model training."""
        try:
            self.logger.info("Starting automatic ML training...")
            
            # This will automatically:
            # 1. Download historical data
            # 2. Engineer features
            # 3. Train multiple models
            # 4. Validate performance
            # 5. Deploy best models
            success = await self.automated_trainer.startup_training()
            
            if success:
                self.logger.info("✅ ML training completed successfully")
                self.component_status["ml_training"] = True
            else:
                self.logger.warning("⚠️ ML training failed, will use cached models")
                self.component_status["ml_training"] = False
            
            return success
            
        except Exception as e:
            self.logger.error(f"ML training failed: {e}")
            return False
    
    async def _start_services(self) -> bool:
        """Start API and dashboard services."""
        try:
            self.logger.info("Starting services...")
            
            # Start trading API
            self.trading_api = TradingAPI(
                self.config,
                self.supervisor_agent,
                self.risk_manager,
                self.performance_monitor
            )
            asyncio.create_task(self.trading_api.start())
            self.component_status["trading_api"] = True
            
            # Start dashboard
            self.dashboard_manager = DashboardManager(
                self.config,
                self.database_manager,
                self.performance_monitor
            )
            asyncio.create_task(self.dashboard_manager.start())
            self.component_status["dashboard"] = True
            
            # Start main trading loop
            asyncio.create_task(self._main_trading_loop())
            self.component_status["trading_loop"] = True
            
            self.logger.info("✅ Services started")
            return True
            
        except Exception as e:
            self.logger.error(f"Service startup failed: {e}")
            return False
    
    async def _main_trading_loop(self):
        """Main trading loop that coordinates all agents."""
        while self.is_running:
            try:
                # Check if we're in trading hours
                if not self._is_trading_hours():
                    await asyncio.sleep(60)  # Check every minute
                    continue
                
                # Get market data
                await self.data_agent.update_market_data()
                
                # Generate trading signals
                await self.supervisor_agent.process_market_update()
                
                # Small delay to prevent excessive CPU usage
                await asyncio.sleep(1)  # 1 second between iterations
                
            except Exception as e:
                self.logger.error(f"Error in main trading loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def _is_trading_hours(self) -> bool:
        """Check if we're currently in trading hours."""
        # For now, return True for continuous operation
        # TODO: Implement proper trading hours check
        return True
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.info(f"Received signal {signum}, initiating shutdown...")
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def run_forever(self):
        """Keep the system running until shutdown is requested."""
        try:
            await self.shutdown_event.wait()
        except KeyboardInterrupt:
            self.logger.info("Keyboard interrupt received")
            await self.shutdown()
    
    async def shutdown(self):
        """Gracefully shutdown the trading system."""
        if not self.is_running:
            return
        
        self.logger.info("Shutting down AI Trading System...")
        self.is_running = False
        
        try:
            # Stop trading loop
            self.shutdown_event.set()
            
            # Shutdown agents
            if self.supervisor_agent:
                await self.supervisor_agent.shutdown()
            
            if self.ml_agent:
                await self.ml_agent.shutdown()
            
            if self.technical_agent:
                await self.technical_agent.shutdown()
            
            if self.data_agent:
                await self.data_agent.shutdown()
            
            # Shutdown core components
            if hasattr(self, 'hybrid_trading_manager') and self.hybrid_trading_manager:
                await self.hybrid_trading_manager.shutdown()
            
            if self.execution_engine:
                await self.execution_engine.shutdown()
            
            if self.performance_monitor:
                await self.performance_monitor.shutdown()
            
            if self.database_manager:
                await self.database_manager.close()
            
            self.logger.info("✅ AI Trading System shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status."""
        return {
            "is_running": self.is_running,
            "startup_time": self.startup_time.isoformat() if self.startup_time else None,
            "component_status": self.component_status,
            "config": {
                "trading_mode": self.config.ACTIVE_TRADING_MODE,
                "auto_train": self.config.AUTO_TRAIN_ON_STARTUP,
                "has_upstox": self.config.has_upstox_keys(),
                "has_ai": self.config.has_ai_keys()
            }
        }
