import { useState, useEffect } from 'react';
import { apiService } from '../../services/api';
import useTradingStore from '../../stores/useTradingStore';

const TradingForm = () => {
  const { currentPrice, setCurrentPrice } = useTradingStore();
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [side, setSide] = useState('BUY');
  const [orderType, setOrderType] = useState('MARKET');
  const [quantity, setQuantity] = useState('');
  const [price, setPrice] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  useEffect(() => {
    // Set current price as default limit price
    if (currentPrice && orderType === 'LIMIT' && !price) {
      setPrice(currentPrice.price);
    }
  }, [currentPrice, orderType, price]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      const orderData = {
        symbol,
        side,
        type: orderType,
        quantity: parseFloat(quantity),
        ...(orderType === 'LIMIT' && { price: parseFloat(price) }),
      };

      const response = await fetch('http://localhost:8000/api/order/place', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(orderData),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to place order');
      }

      setSuccess(`Order placed successfully! Order ID: ${data.order_id}`);
      
      // Reset form
      setQuantity('');
      if (orderType === 'MARKET') {
        setPrice('');
      }
      
      // Refresh orders list (would trigger via store update)
      setTimeout(() => setSuccess(null), 5000);
    } catch (err) {
      setError(err.message || 'Failed to place order');
      setTimeout(() => setError(null), 5000);
    } finally {
      setLoading(false);
    }
  };

  const calculateTotal = () => {
    if (!quantity || !price) return '0.00';
    const total = parseFloat(quantity) * parseFloat(price);
    return total.toFixed(2);
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <h2 className="text-xl font-bold text-white mb-4">Place Order</h2>
      
      {error && (
        <div className="mb-4 p-3 bg-red-900 text-red-200 rounded">
          {error}
        </div>
      )}
      
      {success && (
        <div className="mb-4 p-3 bg-green-900 text-green-200 rounded">
          {success}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Symbol */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Symbol
          </label>
          <select
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
          >
            <option value="BTCUSDT">BTC/USDT</option>
            <option value="ETHUSDT">ETH/USDT</option>
          </select>
        </div>

        {/* Side */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Side
          </label>
          <div className="flex space-x-2">
            <button
              type="button"
              onClick={() => setSide('BUY')}
              className={`flex-1 py-2 rounded-lg font-medium transition-colors ${
                side === 'BUY'
                  ? 'bg-green-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
              }`}
            >
              BUY
            </button>
            <button
              type="button"
              onClick={() => setSide('SELL')}
              className={`flex-1 py-2 rounded-lg font-medium transition-colors ${
                side === 'SELL'
                  ? 'bg-red-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
              }`}
            >
              SELL
            </button>
          </div>
        </div>

        {/* Order Type */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Order Type
          </label>
          <select
            value={orderType}
            onChange={(e) => {
              setOrderType(e.target.value);
              if (e.target.value === 'MARKET') {
                setPrice('');
              } else if (currentPrice) {
                setPrice(currentPrice.price);
              }
            }}
            className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
          >
            <option value="MARKET">Market</option>
            <option value="LIMIT">Limit</option>
          </select>
        </div>

        {/* Quantity */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Quantity
          </label>
          <input
            type="number"
            step="0.00000001"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
            placeholder="0.00"
            required
            className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
          />
        </div>

        {/* Price (for LIMIT orders) */}
        {orderType === 'LIMIT' && (
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Price (USDT)
            </label>
            <input
              type="number"
              step="0.01"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder={currentPrice?.price || "0.00"}
              required
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            />
          </div>
        )}

        {/* Total */}
        {orderType === 'LIMIT' && quantity && price && (
          <div className="bg-gray-700 rounded-lg p-3">
            <div className="flex justify-between text-sm">
              <span className="text-gray-400">Total:</span>
              <span className="text-white font-bold">{calculateTotal()} USDT</span>
            </div>
          </div>
        )}

        {/* Current Price */}
        {currentPrice && (
          <div className="text-sm text-gray-400">
            Current Price: ${parseFloat(currentPrice.price).toLocaleString('en-US', {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading}
          className={`w-full py-3 rounded-lg font-medium transition-colors ${
            side === 'BUY'
              ? 'bg-green-600 hover:bg-green-700 text-white'
              : 'bg-red-600 hover:bg-red-700 text-white'
          } disabled:opacity-50 disabled:cursor-not-allowed`}
        >
          {loading ? 'Placing Order...' : `${side} ${symbol.split('USDT')[0]}`}
        </button>
      </form>
    </div>
  );
};

export default TradingForm;

