import { useState, useEffect } from 'react';
import BotCard from '../components/bots/BotCard';
import BotCreator from '../components/bots/BotCreator';
import { apiService } from '../services/api';

const Bots = () => {
  const [bots, setBots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showCreator, setShowCreator] = useState(false);

  useEffect(() => {
    fetchBots();
    // Refresh every 5 seconds
    const interval = setInterval(fetchBots, 5000);
    return () => clearInterval(interval);
  }, []);

  const fetchBots = async () => {
    try {
      const response = await apiService.listBots();
      setBots(response || []);
    } catch (error) {
      console.error('Error fetching bots:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleBotCreated = () => {
    setShowCreator(false);
    fetchBots();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-900 text-white p-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-gray-400">Loading bots...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-3xl font-bold">Trading Bots</h1>
          <button
            onClick={() => setShowCreator(!showCreator)}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium"
          >
            {showCreator ? 'Cancel' : '+ Create Bot'}
          </button>
        </div>

        {/* Bot Creator */}
        {showCreator && (
          <div className="mb-6">
            <BotCreator onBotCreated={handleBotCreated} />
          </div>
        )}

        {/* Bots List */}
        {bots.length === 0 ? (
          <div className="bg-gray-800 rounded-lg p-8 text-center">
            <div className="text-gray-400 mb-4">No bots created yet</div>
            <button
              onClick={() => setShowCreator(true)}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium"
            >
              Create Your First Bot
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {bots.map((bot) => (
              <BotCard key={bot.bot_id} bot={bot} onUpdate={fetchBots} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default Bots;
