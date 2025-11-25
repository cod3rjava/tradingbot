import { useState, useEffect } from 'react';
import { apiService } from '../../services/api';

const BacktestForm = ({ onResult }) => {
  const [strategies, setStrategies] = useState([]);
  const [selectedStrategy, setSelectedStrategy] = useState(null);
  const [config, setConfig] = useState({});
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [interval, setInterval] = useState('1h');
  const [initialCapital, setInitialCapital] = useState(10000);
  const [loading, setLoading] = useState(false);
  const [loadingStrategies, setLoadingStrategies] = useState(true);
  const [error, setError] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [selectedDataset, setSelectedDataset] = useState('');
  const [loadingDatasets, setLoadingDatasets] = useState(false);

  useEffect(() => {
    fetchStrategies();
    fetchDatasets();
  }, []);

  const fetchDatasets = async () => {
    setLoadingDatasets(true);
    try {
      const response = await fetch('http://localhost:8000/api/historical-data/list');
      const data = await response.json();
      if (data.success) {
        setDatasets(data.datasets || []);
      }
    } catch (err) {
      console.error('Error fetching datasets:', err);
    } finally {
      setLoadingDatasets(false);
    }
  };

  useEffect(() => {
    if (selectedStrategy) {
      setConfig(selectedStrategy.default_config);
    }
  }, [selectedStrategy]);

  const fetchStrategies = async () => {
    setLoadingStrategies(true);
    setError(null);
    try {
      console.log('Fetching strategies...');
      const response = await apiService.listStrategies();
      console.log('Strategies response:', response);
      const strategiesList = response.strategies || response || [];
      setStrategies(strategiesList);
      if (strategiesList.length > 0) {
        setSelectedStrategy(strategiesList[0]);
      } else {
        setError('No strategies available');
      }
    } catch (error) {
      console.error('Error fetching strategies:', error);
      setError(`Failed to load strategies: ${error.message || 'Unknown error'}`);
    } finally {
      setLoadingStrategies(false);
    }
  };

  const handleRun = async (e) => {
    e.preventDefault();
    if (!selectedStrategy) return;

    setLoading(true);
    setError(null);

    try {
      const response = await fetch('http://localhost:8000/api/backtest/run', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          strategy_id: selectedStrategy.id,
          symbol,
          config,
          interval,
          initial_capital: initialCapital,
          use_stored_data: true,
          dataset_id: selectedDataset || null,
        }),
      });

      const data = await response.json();
      console.log('Backtest response:', data);

      if (!response.ok) {
        throw new Error(data.detail || 'Backtest failed');
      }

      if (!data.success) {
        throw new Error(data.error || 'Backtest failed');
      }

      console.log('Calling onResult with:', data);
      if (onResult) {
        onResult(data);
      }
    } catch (err) {
      setError(err.message || 'Failed to run backtest');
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
      <h2 className="text-xl font-bold text-white mb-4">Run Backtest</h2>

      {error && (
        <div className="mb-4 p-3 bg-red-900 text-red-200 rounded">
          <div className="flex items-center justify-between">
            <span>{error}</span>
            <button
              onClick={fetchStrategies}
              className="ml-2 px-3 py-1 bg-red-700 hover:bg-red-600 rounded text-sm"
            >
              Retry
            </button>
          </div>
        </div>
      )}

      <form onSubmit={handleRun} className="space-y-4">
        {/* Strategy Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Strategy
          </label>
          {loadingStrategies ? (
            <div className="w-full bg-gray-700 text-gray-400 rounded-lg px-4 py-2 border border-gray-600">
              Loading strategies...
            </div>
          ) : (
            <select
              value={selectedStrategy?.id || ''}
              onChange={(e) => {
                const strategy = strategies.find(s => s.id === e.target.value);
                setSelectedStrategy(strategy);
              }}
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
              disabled={strategies.length === 0}
            >
              {strategies.length === 0 ? (
                <option value="">No strategies available</option>
              ) : (
                strategies.map((strategy) => (
                  <option key={strategy.id} value={strategy.id}>
                    {strategy.name}
                  </option>
                ))
              )}
            </select>
          )}
        </div>

        {/* Dataset Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-300 mb-2">
            Use Stored Dataset (Optional)
          </label>
          {loadingDatasets ? (
            <div className="w-full bg-gray-700 text-gray-400 rounded-lg px-4 py-2 border border-gray-600">
              Loading datasets...
            </div>
          ) : (
            <select
              value={selectedDataset}
              onChange={(e) => setSelectedDataset(e.target.value)}
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            >
              <option value="">Use default (auto-detect stored data)</option>
              {datasets.map((dataset) => {
                const datasetId = dataset.dataset_id || `${dataset.symbol}_${dataset.interval}`;
                const startDate = new Date(dataset.start_date).toLocaleDateString();
                const endDate = new Date(dataset.end_date).toLocaleDateString();
                const requestedStart = dataset.requested_start ? new Date(dataset.requested_start).toLocaleDateString() : startDate;
                const requestedEnd = dataset.requested_end && dataset.requested_end !== 'now' ? new Date(dataset.requested_end).toLocaleDateString() : 'Now';
                return (
                  <option key={datasetId} value={datasetId}>
                    {dataset.symbol} {dataset.interval} - {dataset.total_candles} candles ({requestedStart} to {requestedEnd})
                  </option>
                );
              })}
            </select>
          )}
          <p className="mt-1 text-xs text-gray-400">
            Select a specific stored dataset, or leave empty to auto-detect based on symbol/interval
          </p>
        </div>

        {/* Symbol, Interval, Capital */}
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
              Initial Capital ($)
            </label>
            <input
              type="number"
              value={initialCapital}
              onChange={(e) => setInitialCapital(parseFloat(e.target.value))}
              min="100"
              step="100"
              className="w-full bg-gray-700 text-white rounded-lg px-4 py-2 border border-gray-600 focus:border-blue-500 focus:outline-none"
            />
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

        {/* Run Button */}
        <button
          type="submit"
          disabled={loading || !selectedStrategy}
          className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? 'Running Backtest...' : 'Run Backtest'}
        </button>
      </form>
    </div>
  );
};

export default BacktestForm;

