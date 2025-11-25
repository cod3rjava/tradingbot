import StrategyTester from '../components/strategies/StrategyTester';

const Strategies = () => {
  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-7xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Strategy Engine</h1>
        
        <div className="mb-6">
          <StrategyTester />
        </div>
      </div>
    </div>
  );
};

export default Strategies;

