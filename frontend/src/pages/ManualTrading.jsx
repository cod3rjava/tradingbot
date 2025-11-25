import LivePriceTicker from '../components/ticker/LivePriceTicker';
import TradingViewChart from '../components/chart/TradingViewChart';
import TradingForm from '../components/trading/TradingForm';
import OrderBook from '../components/trading/OrderBook';
import { useState, useEffect } from 'react';
import { apiService } from '../services/api';

const ManualTrading = () => {
  const [balance, setBalance] = useState(null);
  const [pnl, setPnl] = useState({ total: 0, percentage: 0 });

  useEffect(() => {
    fetchBalance();
    const interval = setInterval(fetchBalance, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchBalance = async () => {
    try {
      const response = await apiService.getBalance();
      if (response.success) {
        setBalance(response.data);
        calculatePnL(response.data);
      }
    } catch (error) {
      console.error('Error fetching balance:', error);
    }
  };

  const calculatePnL = (balanceData) => {
    // Simple PnL calculation based on initial balance
    const initialBalance = 10000; // Starting USDT
    const currentUSDT = parseFloat(balanceData.balances?.find(b => b.asset === 'USDT')?.free || 0);
    const currentBTC = parseFloat(balanceData.balances?.find(b => b.asset === 'BTC')?.free || 0);
    
    // Get current BTC price for valuation
    // For now, use a simple calculation
    const totalValue = currentUSDT + (currentBTC * 50000); // Approximate BTC value
    const totalPnL = totalValue - initialBalance;
    const pnlPercentage = (totalPnL / initialBalance) * 100;
    
    setPnl({
      total: totalPnL,
      percentage: pnlPercentage,
    });
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Manual Trading</h1>
        
        {/* PnL Display */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Total P&L</div>
            <div className={`text-2xl font-bold ${pnl.total >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              ${pnl.total.toFixed(2)}
            </div>
          </div>
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">P&L %</div>
            <div className={`text-2xl font-bold ${pnl.percentage >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {pnl.percentage.toFixed(2)}%
            </div>
          </div>
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Balance</div>
            <div className="text-2xl font-bold text-white">
              {balance ? (
                <>
                  {parseFloat(balance.balances?.find(b => b.asset === 'USDT')?.free || 0).toFixed(2)} USDT
                </>
              ) : (
                'Loading...'
              )}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          {/* Live Price Ticker */}
          <div className="lg:col-span-1">
            <LivePriceTicker symbol="BTCUSDT" />
          </div>
          
          {/* Trading Form */}
          <div className="lg:col-span-2">
            <TradingForm />
          </div>
        </div>

        {/* Order Book */}
        <div className="mb-6">
          <OrderBook />
        </div>

        {/* Trading Chart */}
        <div className="bg-gray-800 rounded-lg p-6">
          <TradingViewChart symbol="BTCUSDT" />
        </div>
      </div>
    </div>
  );
};

export default ManualTrading;
