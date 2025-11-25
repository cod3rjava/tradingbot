import { create } from 'zustand';

const useTradingStore = create((set, get) => ({
  // Price data
  currentPrice: null,
  currentSymbol: 'BTCUSDT',
  priceHistory: [],
  
  // Balance data
  balance: null,
  
  // WebSocket connection status
  wsConnected: false,
  
  // Actions
  setCurrentPrice: (price) => set({ currentPrice: price }),
  
  setCurrentSymbol: (symbol) => set({ currentSymbol: symbol }),
  
  addPriceToHistory: (priceData) => {
    const history = get().priceHistory;
    const newHistory = [...history, priceData].slice(-100); // Keep last 100 entries
    set({ priceHistory: newHistory });
  },
  
  setBalance: (balance) => set({ balance }),
  
  setWsConnected: (connected) => set({ wsConnected: connected }),
  
  // Reset store
  reset: () => set({
    currentPrice: null,
    priceHistory: [],
    balance: null,
    wsConnected: false,
  }),
}));

export default useTradingStore;

