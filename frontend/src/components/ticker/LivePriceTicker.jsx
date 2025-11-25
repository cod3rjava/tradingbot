import { useEffect, useState } from 'react';
import useTradingStore from '../../stores/useTradingStore';
import { wsService } from '../../services/websocket';
import { apiService } from '../../services/api';

const LivePriceTicker = ({ symbol = 'BTCUSDT' }) => {
  const { currentPrice, setCurrentPrice, setWsConnected, wsConnected } = useTradingStore();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Initial price fetch
    const fetchInitialPrice = async () => {
      try {
        setLoading(true);
        const response = await apiService.getPrice(symbol);
        if (response.success) {
          setCurrentPrice(response.data);
        }
        setError(null);
      } catch (err) {
        console.error('Error fetching initial price:', err);
        setError('Failed to fetch price');
      } finally {
        setLoading(false);
      }
    };

    fetchInitialPrice();

    // Set up WebSocket connection
    const listenerId = `ticker-${symbol}`;
    wsService.subscribe(listenerId, (event, data) => {
      if (event === 'connected') {
        setWsConnected(true);
      } else if (event === 'disconnected') {
        setWsConnected(false);
      } else if (event === 'message' && data.type === 'price_update') {
        setCurrentPrice(data.data);
      } else if (event === 'error') {
        setError('WebSocket error');
      }
    });

    wsService.connect(symbol);

    // Cleanup
    return () => {
      wsService.unsubscribe(listenerId);
    };
  }, [symbol, setCurrentPrice, setWsConnected]);

  if (loading) {
    return (
      <div className="bg-gray-800 text-white p-4 rounded-lg">
        <div className="flex items-center space-x-2">
          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
          <span>Loading price...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-900 text-white p-4 rounded-lg">
        <span>Error: {error}</span>
      </div>
    );
  }

  const price = currentPrice?.price || '0.00';
  const priceNum = parseFloat(price);
  const formattedPrice = priceNum.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });

  return (
    <div className="bg-gray-800 text-white p-4 rounded-lg shadow-lg">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm text-gray-400">{currentPrice?.symbol || symbol}</div>
          <div className="text-2xl font-bold">${formattedPrice}</div>
        </div>
        <div className="flex items-center space-x-2">
          <div className={`w-3 h-3 rounded-full ${wsConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
          <span className="text-xs text-gray-400">
            {wsConnected ? 'Live' : 'Offline'}
          </span>
        </div>
      </div>
    </div>
  );
};

export default LivePriceTicker;

