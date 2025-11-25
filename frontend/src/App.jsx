import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navbar from './components/layout/Navbar';
import Sidebar from './components/layout/Sidebar';
import Dashboard from './pages/Dashboard';
import ManualTrading from './pages/ManualTrading';
import Bots from './pages/Bots';
import Backtesting from './pages/Backtesting';
import Strategies from './pages/Strategies';
import Alerts from './pages/Alerts';
import BinanceData from './pages/BinanceData';
import HistoricalData from './pages/HistoricalData';
import './App.css';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-900">
        <Navbar />
        <div className="flex">
          <Sidebar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/trading" element={<ManualTrading />} />
              <Route path="/strategies" element={<Strategies />} />
              <Route path="/bots" element={<Bots />} />
              <Route path="/backtesting" element={<Backtesting />} />
              <Route path="/alerts" element={<Alerts />} />
              <Route path="/binance-data" element={<BinanceData />} />
              <Route path="/historical-data" element={<HistoricalData />} />
            </Routes>
          </main>
        </div>
      </div>
    </Router>
  );
}

export default App;
