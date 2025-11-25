"""Bot engine for running automated trading strategies."""
import asyncio
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Callable
from enum import Enum
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.bot_models import BotStatus, BotResponse
from services.candle_service import get_candles
from services.paper_trading import paper_trading_engine
from services.price_service import get_price

logger = logging.getLogger(__name__)

# Lazy import to avoid circular dependency
def get_strategies():
    """Lazy import of STRATEGIES to avoid circular dependency."""
    from routes.strategies import STRATEGIES
    return STRATEGIES

class BotEngine:
    """Engine for managing and running trading bots."""
    
    def __init__(self):
        self.bots: Dict[str, Dict] = {}
        self.bot_tasks: Dict[str, asyncio.Task] = {}
        self.bot_logs: Dict[str, List[Dict]] = {}
        self.bot_pnl: Dict[str, Dict] = {}  # Track PnL per bot
    
    def create_bot(
        self,
        name: str,
        strategy_id: str,
        symbol: str,
        config: Dict,
        interval: str = "1h"
    ) -> BotResponse:
        """Create a new bot."""
        bot_id = str(uuid.uuid4())
        
        strategies = get_strategies()
        if strategy_id not in strategies:
            raise ValueError(f"Strategy '{strategy_id}' not found")
        
        strategy = strategies[strategy_id]
        
        bot = {
            "bot_id": bot_id,
            "name": name,
            "strategy_id": strategy_id,
            "strategy_name": strategy.name,
            "symbol": symbol,
            "status": BotStatus.STOPPED,
            "config": config,
            "interval": interval,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        
        self.bots[bot_id] = bot
        self.bot_logs[bot_id] = []
        self.bot_pnl[bot_id] = {
            "initial_balance": 10000.0,  # Starting balance
            "current_balance": 10000.0,
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
        }
        
        self._log(bot_id, f"Bot '{name}' created with strategy '{strategy.name}'")
        
        return BotResponse(**bot)
    
    async def start_bot(self, bot_id: str) -> bool:
        """Start a bot."""
        if bot_id not in self.bots:
            return False
        
        bot = self.bots[bot_id]
        
        if bot["status"] == BotStatus.RUNNING:
            return False
        
        bot["status"] = BotStatus.RUNNING
        bot["updated_at"] = datetime.now()
        
        # Start bot task
        task = asyncio.create_task(self._run_bot(bot_id))
        self.bot_tasks[bot_id] = task
        
        self._log(bot_id, f"Bot '{bot['name']}' started")
        
        # Send bot started alert
        try:
            from services.alerts_manager import alerts_manager
            alerts_manager.send_bot_alert(
                bot_name=bot['name'],
                status="started",
                user_id="default"
            )
        except Exception as e:
            logger.error(f"Error sending bot started alert: {e}")
        
        return True
    
    async def stop_bot(self, bot_id: str) -> bool:
        """Stop a bot."""
        if bot_id not in self.bots:
            return False
        
        bot = self.bots[bot_id]
        
        if bot["status"] != BotStatus.RUNNING:
            return False
        
        bot["status"] = BotStatus.STOPPED
        bot["updated_at"] = datetime.now()
        
        # Cancel bot task
        if bot_id in self.bot_tasks:
            task = self.bot_tasks[bot_id]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self.bot_tasks[bot_id]
        
        self._log(bot_id, f"Bot '{bot['name']}' stopped")
        
        # Send bot stopped alert
        try:
            from services.alerts_manager import alerts_manager
            alerts_manager.send_bot_alert(
                bot_name=bot['name'],
                status="stopped",
                user_id="default"
            )
        except Exception as e:
            logger.error(f"Error sending bot stopped alert: {e}")
        
        return True
    
    async def _run_bot(self, bot_id: str):
        """Run bot loop."""
        bot = self.bots[bot_id]
        strategy_id = bot["strategy_id"]
        symbol = bot["symbol"]
        config = bot["config"]
        interval = bot["interval"]
        
        strategies = get_strategies()
        strategy = strategies[strategy_id]
        
        try:
            while bot["status"] == BotStatus.RUNNING:
                try:
                    # Fetch candles
                    candles = await get_candles(symbol, interval, 100)
                    
                    if len(candles) < 10:
                        self._log(bot_id, "Not enough candle data, waiting...")
                        await asyncio.sleep(60)
                        continue
                    
                    # Generate signal
                    signal_result = strategy.generate_signal(candles, config)
                    
                    signal = signal_result["signal"]
                    confidence = signal_result["confidence"]
                    
                    self._log(
                        bot_id,
                        f"Signal: {signal.upper()} "
                        f"(confidence: {confidence*100:.1f}%) - {signal_result['reason']}"
                    )
                    
                    # Execute trade if signal is strong enough (lowered threshold to 0.6 for more activity)
                    if confidence >= 0.6:
                        if signal in ["buy", "sell"]:
                            self._log(bot_id, f"Executing {signal.upper()} trade (confidence: {confidence*100:.1f}% >= 60%)")
                            await self._execute_bot_trade(bot_id, symbol, signal_result)
                        else:
                            self._log(bot_id, f"Signal is HOLD, skipping trade")
                    else:
                        self._log(bot_id, f"Confidence {confidence*100:.1f}% below threshold (60%), skipping trade")
                    
                    # Wait before next check (based on interval)
                    wait_time = self._get_interval_seconds(interval)
                    await asyncio.sleep(wait_time)
                    
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.error(f"Error in bot {bot_id}: {e}")
                    self._log(bot_id, f"Error: {str(e)}")
                    bot["status"] = BotStatus.ERROR
                    await asyncio.sleep(60)  # Wait before retrying
                    
        except asyncio.CancelledError:
            self._log(bot_id, "Bot task cancelled")
        except Exception as e:
            logger.error(f"Fatal error in bot {bot_id}: {e}")
            bot["status"] = BotStatus.ERROR
            self._log(bot_id, f"Fatal error: {str(e)}")
    
    async def _execute_bot_trade(self, bot_id: str, symbol: str, signal_result: Dict):
        """Execute a trade based on bot signal."""
        try:
            # Get current price
            price_data = await get_price(symbol)
            if not price_data.get("success"):
                return
            
            current_price = float(price_data["data"]["price"])
            signal = signal_result["signal"]
            
            # Import enums
            from core.models import OrderSide, OrderType
            
            # Calculate quantity (use 10% of balance for each trade)
            balance = paper_trading_engine.get_balance()
            usdt_balance = balance.get("USDT", 0)
            
            if signal == "buy":
                if usdt_balance < 100:
                    self._log(bot_id, f"Insufficient balance for BUY: {usdt_balance:.2f} USDT (need 100+)")
                else:
                    quantity = (usdt_balance * 0.1) / current_price  # 10% of balance
                    self._log(bot_id, f"Placing BUY order: {quantity:.6f} {symbol} @ ${current_price:.2f} (balance: {usdt_balance:.2f} USDT)")
                    
                    order = paper_trading_engine.place_order(
                        symbol=symbol,
                        side=OrderSide.BUY,
                        order_type=OrderType.MARKET,
                        quantity=quantity,
                        current_market_price=current_price
                    )
                    
                    self._log(bot_id, f"✅ Executed BUY order: {quantity:.6f} {symbol} @ ${current_price:.2f} (Order ID: {order.order_id})")
                    self._update_pnl(bot_id, order)
                
            elif signal == "sell":
                base_asset = symbol.replace("USDT", "")
                asset_balance = balance.get(base_asset, 0)
                
                if asset_balance <= 0:
                    self._log(bot_id, f"No {base_asset} to sell (balance: {asset_balance})")
                else:
                    quantity = asset_balance * 0.1  # Sell 10% of holdings
                    self._log(bot_id, f"Placing SELL order: {quantity:.6f} {symbol} @ ${current_price:.2f} (balance: {asset_balance:.6f} {base_asset})")
                    
                    order = paper_trading_engine.place_order(
                        symbol=symbol,
                        side=OrderSide.SELL,
                        order_type=OrderType.MARKET,
                        quantity=quantity,
                        current_market_price=current_price
                    )
                    
                    self._log(bot_id, f"✅ Executed SELL order: {quantity:.6f} {symbol} @ ${current_price:.2f} (Order ID: {order.order_id})")
                    self._update_pnl(bot_id, order)
                    
        except Exception as e:
            logger.error(f"Error executing bot trade: {e}")
            self._log(bot_id, f"Trade execution error: {str(e)}")
    
    def _update_pnl(self, bot_id: str, order):
        """Update bot PnL tracking."""
        if bot_id not in self.bot_pnl:
            return
        
        pnl_data = self.bot_pnl[bot_id]
        pnl_data["total_trades"] += 1
        
        # Update balance
        balance = paper_trading_engine.get_balance()
        pnl_data["current_balance"] = balance.get("USDT", 0)
        
        # Simple win/loss tracking (would need more sophisticated logic)
        if order.status == "FILLED":
            # This is simplified - real PnL would track entry/exit prices
            pass
    
    def _get_interval_seconds(self, interval: str) -> int:
        """Convert interval string to seconds."""
        interval_map = {
            "1m": 60,
            "5m": 300,
            "15m": 900,
            "1h": 3600,
            "4h": 14400,
            "1d": 86400,
        }
        return interval_map.get(interval, 3600)
    
    def _log(self, bot_id: str, message: str):
        """Add log entry for a bot."""
        if bot_id not in self.bot_logs:
            self.bot_logs[bot_id] = []
        
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "message": message
        }
        
        self.bot_logs[bot_id].append(log_entry)
        
        # Keep only last 1000 logs
        if len(self.bot_logs[bot_id]) > 1000:
            self.bot_logs[bot_id] = self.bot_logs[bot_id][-1000:]
        
        logger.info(f"Bot {bot_id}: {message}")
    
    def get_bot(self, bot_id: str) -> Optional[BotResponse]:
        """Get bot by ID."""
        if bot_id not in self.bots:
            return None
        
        bot = self.bots[bot_id]
        pnl_data = self.bot_pnl.get(bot_id, {})
        
        # Calculate PnL
        pnl = pnl_data.get("current_balance", 10000) - pnl_data.get("initial_balance", 10000)
        total_trades = pnl_data.get("total_trades", 0)
        win_rate = 0.0
        if total_trades > 0:
            winning = pnl_data.get("winning_trades", 0)
            win_rate = (winning / total_trades) * 100
        
        return BotResponse(
            **bot,
            pnl=pnl,
            total_trades=total_trades,
            win_rate=win_rate
        )
    
    def list_bots(self) -> List[BotResponse]:
        """List all bots."""
        bots = []
        for bot_id in self.bots:
            bot = self.get_bot(bot_id)
            if bot:
                bots.append(bot)
        return bots
    
    def get_logs(self, bot_id: str, limit: int = 100) -> List[Dict]:
        """Get logs for a bot."""
        if bot_id not in self.bot_logs:
            return []
        
        logs = self.bot_logs[bot_id]
        return logs[-limit:] if limit > 0 else logs

# Global instance
bot_engine = BotEngine()

