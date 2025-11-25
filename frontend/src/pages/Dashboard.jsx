import TradingViewChart from '../components/chart/TradingViewChart';
import LivePriceTicker from '../components/ticker/LivePriceTicker';
import { useEffect } from 'react';
import { apiService } from '../services/api';
import useTradingStore from '../stores/useTradingStore';

const Dashboard = () => {
  const { setBalance, balance } = useTradingStore();

  useEffect(() => {
    const fetchBalance = async () => {
      try {
        const response = await apiService.getBalance();
        if (response.success) {
          setBalance(response.data);
        }
      } catch (error) {
        console.error('Error fetching balance:', error);
      }
    };

    fetchBalance();
  }, [setBalance]);

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Dashboard</h1>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          {/* Live Price Ticker */}
          <div className="lg:col-span-1">
            <LivePriceTicker symbol="BTCUSDT" />
          </div>
          
          {/* Balance Card */}
          <div className="lg:col-span-2 bg-gray-800 rounded-lg p-6">
            <h2 className="text-xl font-bold mb-4">Account Balance</h2>
            {balance ? (
              <div>
                <div className="text-sm text-gray-400 mb-2">Mode: {balance.mode}</div>
                <div className="space-y-2">
                  {balance.balances?.map((bal, index) => (
                    <div key={index} className="flex justify-between items-center">
                      <span>{bal.asset}</span>
                      <span className="font-bold">
                        {parseFloat(bal.free).toLocaleString('en-US', {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 8,
                        })}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-gray-400">Loading balance...</div>
            )}
          </div>
        </div>

        {/* Trading Chart */}
        <div className="bg-gray-800 rounded-lg p-6">
          <TradingViewChart symbol="BTCUSDT" />
        </div>
      </div>
    </div>
  );
};

export default Dashboard;

