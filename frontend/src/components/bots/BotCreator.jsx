import { useState, useEffect } from 'react';
import { apiService } from '../../services/api';

const BotCreator = ({ onBotCreated }) => {
  const [strategies, setStrategies] = useState([]);
  const [selectedStrategy, setSelectedStrategy] = useState(null);
  const [config, setConfig] = useState({});
  const [name, setName] = useState('');
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [interval, setInterval] = useState('1h');
  const [enabled, setEnabled] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchStrategies();
  }, []);

  useEffect(() => {
    if (selectedStrategy) {
      setConfig(selectedStrategy.default_config);
    }
  }, [selectedStrategy]);

  const fetchStrategies = async () => {
    try {
      const response = await apiService.listStrategies();
      setStrategies(response.strategies || []);
      if (response.strategies && response.strategies.length > 0) {
        setSelectedStrategy(response.strategies[0]);
      }
    } catch (error) {
      console.error('Error fetching strategies:', error);
      setError('Failed to load strategies');
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!name.trim() || !selectedStrategy) return;

    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/bots/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          name: name.trim(),
          strategy_id: selectedStrategy.id,
          symbol,
          config,
          interval,
          enabled,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to create bot');
      }

      // Reset form
      setName('');
      setSymbol('BTCUSDT');
      setInterval('1h');
      setEnabled(true);
      
      // Notify parent
      if (onBotCreated) {
        onBotCreated();
      }
    } catch (err) {
      setError(err.message || 'Failed to create bot');
    } finally {
      setLoading(false);
    }
  };

  const updateConfig = (key, value) => {
    setConfig({
      ...config,
      [key]: typeof value === 'string' && !isNaN(value) ? parseFloat(value) : value,
    });
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <h2 className="text-xl font-bold text-white mb-4">Create New Bot</h2>

      {error && (
        <div className="mb-4 p-3 bg-red-900 text-red-200 rounded">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Bot Name */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Bot Name
          </label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="My Trading Bot"
            required
            className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
          />
        </div>

        {/* Strategy Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Strategy
          </label>
          <select
            value={selectedStrategy?.id || ''}
            onChange={(e) => {
              const strategy = strategies.find(s => s.id === e.target.value);
              setSelectedStrategy(strategy);
            }}
            className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
          >
            {strategies.map((strategy) => (
              <option key={strategy.id} value={strategy.id}>
                {strategy.name}
              </option>
            ))}
          </select>
        </div>

        {/* Symbol and Interval */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Symbol
            </label>
            <input
              type="text"
              value={symbol}
              onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Interval
            </label>
            <select
              value={interval}
              onChange={(e) => setInterval(e.target.value)}
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            >
              <option value="1m">1m</option>
              <option value="5m">5m</option>
              <option value="15m">15m</option>
              <option value="1h">1h</option>
              <option value="4h">4h</option>
              <option value="1d">1d</option>
            </select>
          </div>
        </div>

        {/* Strategy Configuration */}
        {selectedStrategy && config && (
          <div className="bg-gray-700 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-white mb-3">Strategy Configuration</h3>
            <div className="grid grid-cols-2 gap-4">
              {Object.entries(config).map(([key, value]) => (
                <div key={key}>
                  <label className="block text-sm font-medium text-gray-300 mb-1">
                    {key.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  </label>
                  <input
                    type="number"
                    value={value}
                    onChange={(e) => updateConfig(key, e.target.value)}
                    step={key.includes('threshold') ? '0.01' : '1'}
                    className="w-full bg-gray-600 text-white rounded-lg px-3 py-2 border border-gray-500 focus:border-blue-500 focus:outline-none"
                  />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Auto Start */}
        <div className="flex items-center space-x-2">
          <input
            type="checkbox"
            id="enabled"
            checked={enabled}
            onChange={(e) => setEnabled(e.target.checked)}
            className="w-4 h-4 text-blue-600 bg-gray-700 border-gray-600 rounded focus:ring-blue-500"
          />
          <label htmlFor="enabled" className="text-sm text-gray-300">
            Start bot immediately
          </label>
        </div>

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading || !name.trim() || !selectedStrategy}
          className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? 'Creating...' : 'Create Bot'}
        </button>
      </form>
    </div>
  );
};

export default BotCreator;

