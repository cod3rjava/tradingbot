import { useState, useEffect, useRef } from 'react';
import { apiService } from '../../services/api';

const BotCard = ({ bot, onUpdate }) => {
  const [logs, setLogs] = useState([]);
  const [showLogs, setShowLogs] = useState(false);
  const [wsConnected, setWsConnected] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    if (showLogs && bot.status === 'RUNNING') {
      // Connect to bot logs WebSocket
      const wsUrl = `ws://localhost:8000/api/bots/logs/${bot.bot_id}`;
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setWsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === 'log') {
            setLogs(prev => [...prev, data.data].slice(-100));
          } else if (data.type === 'initial_logs') {
            setLogs(data.logs || []);
          }
        } catch (error) {
          console.error('Error parsing log message:', error);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setWsConnected(false);
      };

      ws.onclose = () => {
        setWsConnected(false);
      };

      return () => {
        if (wsRef.current) {
          wsRef.current.close();
          wsRef.current = null;
        }
      };
    } else {
      // Fetch logs via REST API
      fetchLogs();
    }
  }, [showLogs, bot.bot_id, bot.status]);

  const fetchLogs = async () => {
    try {
      const response = await fetch(`http://localhost:8000/api/bots/${bot.bot_id}/logs?limit=50`);
      if (response.ok) {
        const data = await response.json();
        setLogs(data.logs || []);
      }
    } catch (error) {
      console.error('Error fetching logs:', error);
    }
  };

  const handleStart = async () => {
    try {
      await apiService.startBot(bot.bot_id);
      onUpdate();
    } catch (error) {
      console.error('Error starting bot:', error);
    }
  };

  const handleStop = async () => {
    try {
      await apiService.stopBot(bot.bot_id);
      onUpdate();
    } catch (error) {
      console.error('Error stopping bot:', error);
    }
  };

  const handleDelete = async () => {
    if (window.confirm(`Are you sure you want to delete bot "${bot.name}"?`)) {
      try {
        await apiService.deleteBot(bot.bot_id);
        onUpdate();
      } catch (error) {
        console.error('Error deleting bot:', error);
      }
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'RUNNING':
        return 'bg-green-600';
      case 'STOPPED':
        return 'bg-gray-600';
      case 'PAUSED':
        return 'bg-yellow-600';
      case 'ERROR':
        return 'bg-red-600';
      default:
        return 'bg-gray-600';
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <div className="flex items-start justify-between mb-4">
        <div className="flex-1">
          <div className="flex items-center space-x-3 mb-2">
            <h3 className="text-xl font-bold text-white">{bot.name}</h3>
            <span className={`px-2 py-1 rounded text-xs font-medium ${getStatusColor(bot.status)}`}>
              {bot.status}
            </span>
          </div>
          <div className="text-sm text-gray-400 space-y-1">
            <div>Strategy: {bot.strategy_name}</div>
            <div>Symbol: {bot.symbol}</div>
            <div>Interval: {bot.interval}</div>
          </div>
        </div>
        <div className="flex space-x-2">
          {bot.status === 'RUNNING' ? (
            <button
              onClick={handleStop}
              className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white rounded-lg text-sm font-medium"
            >
              Stop
            </button>
          ) : (
            <button
              onClick={handleStart}
              className="px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg text-sm font-medium"
            >
              Start
            </button>
          )}
          <button
            onClick={handleDelete}
            className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm font-medium"
          >
            Delete
          </button>
        </div>
      </div>

      {/* PnL and Stats */}
      <div className="grid grid-cols-3 gap-4 mb-4">
        <div className="bg-gray-700 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">P&L</div>
          <div className={`text-lg font-bold ${bot.pnl >= 0 ? 'text-green-400' : 'text-red-400'}`}>
            ${bot.pnl.toFixed(2)}
          </div>
        </div>
        <div className="bg-gray-700 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">Trades</div>
          <div className="text-lg font-bold text-white">{bot.total_trades}</div>
        </div>
        <div className="bg-gray-700 rounded-lg p-3">
          <div className="text-xs text-gray-400 mb-1">Win Rate</div>
          <div className="text-lg font-bold text-white">{bot.win_rate.toFixed(1)}%</div>
        </div>
      </div>

      {/* Logs Toggle */}
      <button
        onClick={() => setShowLogs(!showLogs)}
        className="w-full py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg text-sm font-medium mb-2"
      >
        {showLogs ? 'Hide' : 'Show'} Logs
      </button>

      {/* Logs Display */}
      {showLogs && (
        <div className="bg-gray-900 rounded-lg p-4 max-h-64 overflow-y-auto">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm font-medium text-gray-300">Logs</div>
            {bot.status === 'RUNNING' && (
              <div className="flex items-center space-x-2">
                <div className={`w-2 h-2 rounded-full ${wsConnected ? 'bg-green-500' : 'bg-red-500'}`}></div>
                <span className="text-xs text-gray-400">{wsConnected ? 'Live' : 'Offline'}</span>
              </div>
            )}
          </div>
          <div className="space-y-1">
            {logs.length === 0 ? (
              <div className="text-gray-400 text-sm">No logs available</div>
            ) : (
              logs.slice().reverse().map((log, index) => (
                <div key={index} className="text-xs text-gray-300 font-mono">
                  <span className="text-gray-500">
                    {new Date(log.timestamp).toLocaleTimeString()}
                  </span>
                  {' '}
                  {log.message}
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default BotCard;

