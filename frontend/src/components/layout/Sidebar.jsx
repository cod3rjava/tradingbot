import { Link, useLocation } from 'react-router-dom';

const Sidebar = () => {
  const location = useLocation();

  const isActive = (path) => location.pathname === path;

  const menuItems = [
    { path: '/', label: 'Dashboard', icon: '📊' },
    { path: '/trading', label: 'Manual Trading', icon: '💹' },
    { path: '/strategies', label: 'Strategies', icon: '🎯' },
    { path: '/bots', label: 'Bots', icon: '🤖' },
    { path: '/backtesting', label: 'Backtesting', icon: '📈' },
    { path: '/binance-data', label: 'Binance Data', icon: '🔍' },
    { path: '/historical-data', label: 'Historical Data', icon: '📥' },
    { path: '/alerts', label: 'Alerts', icon: '🔔' },
  ];

  return (
    <aside className="w-64 bg-gray-900 text-white min-h-screen">
      <div className="p-4">
        <h2 className="text-xl font-bold mb-6">Navigation</h2>
        <nav className="space-y-2">
          {menuItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`flex items-center space-x-3 px-4 py-3 rounded-lg transition-colors ${
                isActive(item.path)
                  ? 'bg-gray-800 text-white'
                  : 'text-gray-300 hover:bg-gray-800 hover:text-white'
              }`}
            >
              <span className="text-xl">{item.icon}</span>
              <span>{item.label}</span>
            </Link>
          ))}
        </nav>
      </div>
    </aside>
  );
};

export default Sidebar;

