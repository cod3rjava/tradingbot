import { useState, useEffect } from 'react';

const OrderBook = () => {
  const [orders, setOrders] = useState([]);
  const [trades, setTrades] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('orders');

  useEffect(() => {
    fetchOrders();
    fetchTrades();
    
    // Refresh every 2 seconds
    const interval = setInterval(() => {
      fetchOrders();
      fetchTrades();
    }, 2000);

    return () => clearInterval(interval);
  }, []);

  const fetchOrders = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/orders');
      if (response.ok) {
        const data = await response.json();
        setOrders(data);
      }
    } catch (error) {
      console.error('Error fetching orders:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchTrades = async () => {
    try {
      const response = await fetch('http://localhost:8000/api/trades');
      if (response.ok) {
        const data = await response.json();
        setTrades(data);
      }
    } catch (error) {
      console.error('Error fetching trades:', error);
    }
  };

  const cancelOrder = async (orderId) => {
    try {
      const response = await fetch(`http://localhost:8000/api/order/cancel?order_id=${orderId}`, {
        method: 'POST',
      });
      if (response.ok) {
        fetchOrders();
      }
    } catch (error) {
      console.error('Error cancelling order:', error);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString();
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'FILLED':
        return 'text-green-400';
      case 'OPEN':
        return 'text-yellow-400';
      case 'CANCELLED':
        return 'text-gray-400';
      case 'REJECTED':
        return 'text-red-400';
      default:
        return 'text-white';
    }
  };

  if (loading) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="text-gray-400">Loading orders...</div>
      </div>
    );
  }

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <div className="flex space-x-4 mb-4">
        <button
          onClick={() => setActiveTab('orders')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'orders'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
          }`}
        >
          Orders ({orders.length})
        </button>
        <button
          onClick={() => setActiveTab('trades')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            activeTab === 'trades'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
          }`}
        >
          Trades ({trades.length})
        </button>
      </div>

      {activeTab === 'orders' && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-2 text-gray-400">Order ID</th>
                <th className="text-left py-2 text-gray-400">Symbol</th>
                <th className="text-left py-2 text-gray-400">Side</th>
                <th className="text-left py-2 text-gray-400">Type</th>
                <th className="text-right py-2 text-gray-400">Quantity</th>
                <th className="text-right py-2 text-gray-400">Price</th>
                <th className="text-right py-2 text-gray-400">Filled</th>
                <th className="text-left py-2 text-gray-400">Status</th>
                <th className="text-left py-2 text-gray-400">Time</th>
                <th className="text-left py-2 text-gray-400">Action</th>
              </tr>
            </thead>
            <tbody>
              {orders.length === 0 ? (
                <tr>
                  <td colSpan="10" className="text-center py-4 text-gray-400">
                    No orders found
                  </td>
                </tr>
              ) : (
                orders.map((order) => (
                  <tr key={order.order_id} className="border-b border-gray-700 hover:bg-gray-700">
                    <td className="py-2 text-gray-300 text-xs">{order.order_id.substring(0, 8)}...</td>
                    <td className="py-2 text-white">{order.symbol}</td>
                    <td className={`py-2 ${order.side === 'BUY' ? 'text-green-400' : 'text-red-400'}`}>
                      {order.side}
                    </td>
                    <td className="py-2 text-gray-300">{order.type}</td>
                    <td className="py-2 text-right text-white">{order.quantity}</td>
                    <td className="py-2 text-right text-white">
                      {order.price ? `$${parseFloat(order.price).toFixed(2)}` : 'Market'}
                    </td>
                    <td className="py-2 text-right text-gray-300">{order.filled_quantity}</td>
                    <td className={`py-2 ${getStatusColor(order.status)}`}>{order.status}</td>
                    <td className="py-2 text-gray-400 text-xs">{formatDate(order.created_at)}</td>
                    <td className="py-2">
                      {order.status === 'OPEN' && (
                        <button
                          onClick={() => cancelOrder(order.order_id)}
                          className="text-red-400 hover:text-red-300 text-xs"
                        >
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'trades' && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="text-left py-2 text-gray-400">Trade ID</th>
                <th className="text-left py-2 text-gray-400">Symbol</th>
                <th className="text-left py-2 text-gray-400">Side</th>
                <th className="text-right py-2 text-gray-400">Quantity</th>
                <th className="text-right py-2 text-gray-400">Price</th>
                <th className="text-right py-2 text-gray-400">Total</th>
                <th className="text-left py-2 text-gray-400">Time</th>
              </tr>
            </thead>
            <tbody>
              {trades.length === 0 ? (
                <tr>
                  <td colSpan="7" className="text-center py-4 text-gray-400">
                    No trades found
                  </td>
                </tr>
              ) : (
                trades.map((trade) => (
                  <tr key={trade.trade_id} className="border-b border-gray-700 hover:bg-gray-700">
                    <td className="py-2 text-gray-300 text-xs">{trade.trade_id.substring(0, 8)}...</td>
                    <td className="py-2 text-white">{trade.symbol}</td>
                    <td className={`py-2 ${trade.side === 'BUY' ? 'text-green-400' : 'text-red-400'}`}>
                      {trade.side}
                    </td>
                    <td className="py-2 text-right text-white">{trade.quantity}</td>
                    <td className="py-2 text-right text-white">${parseFloat(trade.price).toFixed(2)}</td>
                    <td className="py-2 text-right text-white">
                      ${(parseFloat(trade.quantity) * parseFloat(trade.price)).toFixed(2)}
                    </td>
                    <td className="py-2 text-gray-400 text-xs">{formatDate(trade.timestamp)}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default OrderBook;

