import { Link, useLocation } from 'react-router-dom';

const Navbar = () => {
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  return (
    <nav className="bg-gray-800 text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex items-center">
            <Link to="/" className="flex items-center space-x-2">
              <span className="text-2xl font-bold">🚀 Trading Bot</span>
            </Link>
          </div>
          
          <div className="flex items-center space-x-4">
            <Link
              to="/"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Dashboard
            </Link>
            <Link
              to="/trading"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/trading')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Manual Trading
            </Link>
            <Link
              to="/strategies"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/strategies')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Strategies
            </Link>
            <Link
              to="/bots"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/bots')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Bots
            </Link>
            <Link
              to="/backtesting"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/backtesting')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Backtesting
            </Link>
            <Link
              to="/alerts"
              className={`px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive('/alerts')
                  ? 'bg-gray-900 text-white'
                  : 'text-gray-300 hover:bg-gray-700 hover:text-white'
              }`}
            >
              Alerts
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
};

export default Navbar;

