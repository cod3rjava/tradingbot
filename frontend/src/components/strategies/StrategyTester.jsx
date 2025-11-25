import { useState, useEffect } from 'react';
import { apiService } from '../../services/api';

const StrategyTester = () => {
  const [strategies, setStrategies] = useState([]);
  const [selectedStrategy, setSelectedStrategy] = useState(null);
  const [config, setConfig] = useState({});
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [interval, setInterval] = useState('1h');
  const [limit, setLimit] = useState(100);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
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
      const response = await fetch('http://localhost:8000/api/strategies/list');
      const data = await response.json();
      setStrategies(data.strategies || []);
      if (data.strategies && data.strategies.length > 0) {
        setSelectedStrategy(data.strategies[0]);
      }
    } catch (error) {
      console.error('Error fetching strategies:', error);
      setError('Failed to load strategies');
    }
  };

  const handleTest = async () => {
    if (!selectedStrategy) return;

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await fetch('http://localhost:8000/api/strategies/test', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          strategy_id: selectedStrategy.id,
          symbol,
          config,
          interval,
          limit,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Failed to test strategy');
      }

      setResult(data);
    } catch (err) {
      setError(err.message || 'Failed to test strategy');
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

  const getSignalColor = (signal) => {
    switch (signal) {
      case 'buy':
        return 'text-green-400';
      case 'sell':
        return 'text-red-400';
      default:
        return 'text-gray-400';
    }
  };

  const getSignalBg = (signal) => {
    switch (signal) {
      case 'buy':
        return 'bg-green-900';
      case 'sell':
        return 'bg-red-900';
      default:
        return 'bg-gray-800';
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <h2 className="text-xl font-bold text-white mb-4">Strategy Tester</h2>

      {error && (
        <div className="mb-4 p-3 bg-red-900 text-red-200 rounded">
          {error}
        </div>
      )}

      <div className="space-y-4">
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
          {selectedStrategy && (
            <p className="text-sm text-gray-400 mt-1">{selectedStrategy.description}</p>
          )}
        </div>

        {/* Symbol and Settings */}
        <div className="grid grid-cols-3 gap-4">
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
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Candles
            </label>
            <input
              type="number"
              value={limit}
              onChange={(e) => setLimit(parseInt(e.target.value))}
              min="10"
              max="1000"
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            />
          </div>
        </div>

        {/* Strategy Configuration */}
        {selectedStrategy && config && (
          <div className="bg-gray-700 rounded-lg p-4">
            <h3 className="text-lg font-semibold text-white mb-3">Configuration</h3>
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

        {/* Test Button */}
        <button
          onClick={handleTest}
          disabled={loading || !selectedStrategy}
          className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? 'Testing...' : 'Test Strategy'}
        </button>

        {/* Results */}
        {result && result.signal && (
          <div className={`${getSignalBg(result.signal.signal)} rounded-lg p-4`}>
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-lg font-semibold text-white">Signal</h3>
              <span className={`text-2xl font-bold ${getSignalColor(result.signal.signal)}`}>
                {result.signal.signal.toUpperCase()}
              </span>
            </div>
            <div className="text-sm text-gray-300 mb-2">
              <div>Confidence: {(result.signal.confidence * 100).toFixed(1)}%</div>
              <div>Reason: {result.signal.reason}</div>
              <div>Price: ${result.last_price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
            </div>
            {result.signal.indicators && Object.keys(result.signal.indicators).length > 0 && (
              <div className="mt-3 pt-3 border-t border-gray-600">
                <div className="text-xs text-gray-400">Indicators:</div>
                <div className="text-sm text-gray-300">
                  {Object.entries(result.signal.indicators).map(([key, value]) => (
                    <div key={key}>
                      {key}: {typeof value === 'number' ? value.toFixed(2) : JSON.stringify(value)}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default StrategyTester;

