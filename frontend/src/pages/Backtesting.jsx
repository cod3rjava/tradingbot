import { useState } from 'react';
import BacktestForm from '../components/backtesting/BacktestForm';
import BacktestResults from '../components/backtesting/BacktestResults';

const Backtesting = () => {
  const [results, setResults] = useState(null);

  const handleResult = (data) => {
    setResults(data);
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Backtesting</h1>
        
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
          {/* Backtest Form */}
          <div className="lg:col-span-1">
            <BacktestForm onResult={handleResult} />
          </div>
          
          {/* Results */}
          <div className="lg:col-span-2">
            {results ? (
              <BacktestResults results={results} />
            ) : (
              <div className="bg-gray-800 rounded-lg p-6">
                <div className="text-gray-400 text-center">
                  Run a backtest to see results here
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Backtesting;
