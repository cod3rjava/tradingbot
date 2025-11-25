import { useState, useEffect } from 'react';

export default function HistoricalData() {
  const [symbol, setSymbol] = useState('BTCUSDT');
  const [interval, setInterval] = useState('1h');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [apiKey, setApiKey] = useState('');
  const [apiSecret, setApiSecret] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [loadingDatasets, setLoadingDatasets] = useState(false);

  useEffect(() => {
    loadDatasets();
  }, []);

  const loadDatasets = async () => {
    setLoadingDatasets(true);
    try {
      const response = await fetch('http://localhost:8000/api/historical-data/list');
      const data = await response.json();
      if (data.success) {
        setDatasets(data.datasets || []);
      }
    } catch (err) {
      console.error('Error loading datasets:', err);
    } finally {
      setLoadingDatasets(false);
    }
  };

  const handleFetch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const payload = {
        symbol,
        interval,
        start_date: startDate,
        end_date: endDate || null,
        api_key: apiKey || null,
        api_secret: apiSecret || null
      };

      const response = await fetch('http://localhost:8000/api/historical-data/fetch', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (data.success) {
        setResult(data);
        await loadDatasets(); // Reload datasets list
      } else {
        setError(data.error || 'Failed to fetch historical data');
      }
    } catch (err) {
      setError(err.message);
      console.error('Error fetching historical data:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateStr) => {
    return new Date(dateStr).toLocaleString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="p-6 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">Fetch Historical Data</h1>
        <p className="text-gray-600">
          Fetch historical data from Binance Live API and store it locally. 
          This data will be used for backtesting instead of fetching from API each time.
        </p>
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
        <h3 className="font-semibold text-blue-900 mb-2">How it works:</h3>
        <ol className="list-decimal list-inside space-y-1 text-sm text-blue-800">
          <li>Fetch historical data from Binance Live API (requires API keys)</li>
          <li>Data is stored locally in CSV files</li>
          <li>Backtesting automatically uses stored data (no live API calls during backtesting)</li>
          <li>Safe: Backtesting uses stored data, not live trading</li>
        </ol>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Fetch Form */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">Fetch New Data</h2>
          
          <form onSubmit={handleFetch} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Symbol
              </label>
              <input
                type="text"
                value={symbol}
                onChange={(e) => setSymbol(e.target.value.toUpperCase())}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="BTCUSDT"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Interval
              </label>
              <select
                value={interval}
                onChange={(e) => setInterval(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              >
                <option value="1m">1 Minute</option>
                <option value="5m">5 Minutes</option>
                <option value="15m">15 Minutes</option>
                <option value="1h">1 Hour</option>
                <option value="4h">4 Hours</option>
                <option value="1d">1 Day</option>
              </select>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Start Date <span className="text-red-500">*</span>
              </label>
              <input
                type="datetime-local"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
              <p className="text-xs text-gray-500 mt-1">Format: YYYY-MM-DDTHH:MM</p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                End Date (Optional)
              </label>
              <input
                type="datetime-local"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <p className="text-xs text-gray-500 mt-1">Leave empty to fetch until now</p>
            </div>

            <div className="bg-yellow-50 border border-yellow-200 rounded p-3">
              <p className="text-sm text-yellow-800">
                <strong>API Keys:</strong> If not provided, will use keys from backend .env file.
                You can also provide them here for one-time fetch.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                API Key (Optional)
              </label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Leave empty to use .env keys"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                API Secret (Optional)
              </label>
              <input
                type="password"
                value={apiSecret}
                onChange={(e) => setApiSecret(e.target.value)}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="Leave empty to use .env keys"
              />
            </div>

            {error && (
              <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded">
                <strong>Error:</strong> {error}
              </div>
            )}

            {result && result.success && (
              <div className="bg-green-50 border border-green-200 text-green-700 px-4 py-3 rounded">
                <strong>Success!</strong>
                <ul className="mt-2 text-sm list-disc list-inside space-y-1">
                  <li>Total candles: {result.total_candles}</li>
                  <li>Period: {formatDate(result.start_date)} to {formatDate(result.end_date)}</li>
                  <li>Saved to: {result.file_path}</li>
                </ul>
                
                {result.api_info && (
                  <div className="mt-4 pt-4 border-t border-green-300">
                    <strong className="block mb-2">API URL(s) Used:</strong>
                    {result.api_info.note && (
                      <p className="text-xs text-green-600 mb-2 italic">{result.api_info.note}</p>
                    )}
                    
                    {result.api_info.api_url ? (
                      // Single URL
                      <div className="bg-white rounded p-3 mt-2">
                        <div className="text-xs text-gray-500 mb-1">Full API URL:</div>
                        <code className="text-xs text-gray-800 break-all block bg-gray-50 p-2 rounded border">
                          {result.api_info.api_url}
                        </code>
                        <div className="mt-2 text-xs text-gray-600">
                          <strong>curl command:</strong>
                          <code className="block bg-gray-50 p-2 rounded border mt-1 break-all">
                            curl -X GET "{result.api_info.api_url}"
                          </code>
                        </div>
                      </div>
                    ) : result.api_info.full_range_url ? (
                      // Multiple chunks
                      <div className="space-y-3">
                        <div className="bg-white rounded p-3">
                          <div className="text-xs text-gray-500 mb-1">Full Range URL (Note: Binance limit is 1000 candles per request):</div>
                          <code className="text-xs text-gray-800 break-all block bg-gray-50 p-2 rounded border">
                            {result.api_info.full_range_url}
                          </code>
                          <div className="mt-2 text-xs text-gray-600">
                            <strong>curl command:</strong>
                            <code className="block bg-gray-50 p-2 rounded border mt-1 break-all">
                              curl -X GET "{result.api_info.full_range_url}"
                            </code>
                          </div>
                        </div>
                        
                        {result.api_info.first_chunk_url && (
                          <details className="bg-white rounded p-3">
                            <summary className="text-xs font-semibold text-gray-700 cursor-pointer">
                              Show all {result.api_info.all_urls?.length || 0} chunk URLs
                            </summary>
                            <div className="mt-2 space-y-2">
                              {result.api_info.all_urls?.map((url, idx) => (
                                <div key={idx} className="bg-gray-50 p-2 rounded border">
                                  <div className="text-xs text-gray-500 mb-1">Chunk {idx + 1}:</div>
                                  <code className="text-xs text-gray-800 break-all block">
                                    {url}
                                  </code>
                                </div>
                              ))}
                            </div>
                          </details>
                        )}
                      </div>
                    ) : null}
                  </div>
                )}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              <span className={loading ? 'animate-spin' : ''}>🔄</span>
              {loading ? 'Fetching Data...' : 'Fetch Historical Data'}
            </button>
          </form>
        </div>

        {/* Stored Datasets */}
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Stored Datasets</h2>
            <button
              onClick={loadDatasets}
              disabled={loadingDatasets}
              className="px-3 py-1 text-sm bg-gray-100 hover:bg-gray-200 rounded disabled:opacity-50"
            >
              {loadingDatasets ? 'Loading...' : '🔄 Refresh'}
            </button>
          </div>

          {datasets.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <p>No stored datasets yet.</p>
              <p className="text-sm mt-2">Fetch data using the form on the left.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {datasets.map((dataset, index) => (
                <div key={index} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h3 className="font-semibold text-gray-900">
                        {dataset.symbol} - {dataset.interval}
                      </h3>
                      <p className="text-sm text-gray-600">
                        {dataset.total_candles} candles
                      </p>
                    </div>
                    <span className="text-xs bg-green-100 text-green-800 px-2 py-1 rounded">
                      Stored
                    </span>
                  </div>
                  <div className="text-xs text-gray-500 space-y-1">
                    <p>Period: {formatDate(dataset.start_date)} to {formatDate(dataset.end_date)}</p>
                    <p>Fetched: {formatDate(dataset.fetched_at)}</p>
                    <p>Source: {dataset.source}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

