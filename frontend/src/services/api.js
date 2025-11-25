import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000, // 10 second timeout
});

// Add request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('[API] Request error:', error);
    return Promise.reject(error);
  }
);

// Add response interceptor for error handling
api.interceptors.response.use(
  (response) => {
    console.log(`[API] Response from ${response.config.url}:`, response.status);
    return response;
  },
  (error) => {
    console.error('[API] Response error:', error.message, error.response?.data);
    return Promise.reject(error);
  }
);

// API endpoints
export const apiService = {
  // Health check
  health: async () => {
    const response = await api.get('/health');
    return response.data;
  },

  // Get price for a symbol
  getPrice: async (symbol) => {
    const response = await api.get(`/api/price`, {
      params: { symbol },
    });
    return response.data;
  },

  // Get account balance
  getBalance: async () => {
    const response = await api.get('/api/balance');
    return response.data;
  },

  // Trading endpoints
  placeOrder: async (orderData) => {
    const response = await api.post('/api/order/place', orderData);
    return response.data;
  },

  getOrders: async (symbol = null, status = null) => {
    const params = {};
    if (symbol) params.symbol = symbol;
    if (status) params.status = status;
    const response = await api.get('/api/orders', { params });
    return response.data;
  },

  getTrades: async (symbol = null) => {
    const params = {};
    if (symbol) params.symbol = symbol;
    const response = await api.get('/api/trades', { params });
    return response.data;
  },

  cancelOrder: async (orderId) => {
    const response = await api.post('/api/order/cancel', null, {
      params: { order_id: orderId },
    });
    return response.data;
  },

  // Strategy endpoints
  listStrategies: async () => {
    const response = await api.get('/api/strategies/list');
    return response.data;
  },

  testStrategy: async (strategyId, symbol, config, interval = '1h', limit = 100) => {
    const response = await api.post('/api/strategies/test', {
      strategy_id: strategyId,
      symbol,
      config,
      interval,
      limit,
    });
    return response.data;
  },

  // Bot endpoints
  listBots: async () => {
    const response = await api.get('/api/bots');
    return response.data;
  },

  getBot: async (botId) => {
    const response = await api.get(`/api/bots/${botId}`);
    return response.data;
  },

  createBot: async (botData) => {
    const response = await api.post('/api/bots/create', botData);
    return response.data;
  },

  startBot: async (botId) => {
    const response = await api.post(`/api/bots/${botId}/start`);
    return response.data;
  },

  stopBot: async (botId) => {
    const response = await api.post(`/api/bots/${botId}/stop`);
    return response.data;
  },

  getBotStatus: async (botId) => {
    const response = await api.get(`/api/bots/${botId}/status`);
    return response.data;
  },

  getBotLogs: async (botId, limit = 100) => {
    const response = await api.get(`/api/bots/${botId}/logs`, {
      params: { limit },
    });
    return response.data;
  },

  deleteBot: async (botId) => {
    const response = await api.delete(`/api/bots/${botId}`);
    return response.data;
  },

  // Backtesting endpoints
  runBacktest: async (strategyId, symbol, config, interval = '1h', initialCapital = 10000) => {
    const response = await api.post('/api/backtest/run', {
      strategy_id: strategyId,
      symbol,
      config,
      interval,
      initial_capital: initialCapital,
    });
    return response.data;
  },

  // Alerts endpoints
  getAlertsStatus: async () => {
    const response = await api.get('/api/alerts/status');
    return response.data;
  },

  getAlertHistory: async (limit = 100) => {
    const response = await api.get('/api/alerts/history', {
      params: { limit },
    });
    return response.data;
  },

  testAlert: async (channel, userId = 'default') => {
    const response = await api.post('/api/alerts/test', {
      channel,
      user_id: userId,
    });
    return response.data;
  },

  subscribeWebPush: async (userId, subscription) => {
    const response = await api.post('/api/alerts/webpush/subscribe', {
      user_id: userId,
      subscription,
    });
    return response.data;
  },

  unsubscribeWebPush: async (userId) => {
    const response = await api.delete('/api/alerts/webpush/subscribe', {
      params: { user_id: userId },
    });
    return response.data;
  },

  getVapidKey: async () => {
    const response = await api.get('/api/alerts/webpush/vapid-key');
    return response.data;
  },
};

export default api;

