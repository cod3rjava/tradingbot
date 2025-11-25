import { useEffect, useRef, useState } from 'react';

const BacktestResults = ({ results }) => {
  const equityChartRef = useRef(null);
  const drawdownChartRef = useRef(null);
  const equityChartInstance = useRef(null);
  const drawdownChartInstance = useRef(null);
  const [chartLib, setChartLib] = useState(null);
  const [error, setError] = useState(null);

  // Dynamically import lightweight-charts
  useEffect(() => {
    import('lightweight-charts')
      .then((module) => {
        setChartLib(module);
      })
      .catch((err) => {
        console.error('Failed to load lightweight-charts:', err);
        setError('Failed to load chart library');
      });
  }, []);

  useEffect(() => {
    if (!results || !results.results || !chartLib) return;

    // Initialize equity curve chart
    if (equityChartRef.current && results.results.equity_curve) {
      // Clear any previous errors
      setError(null);
      
      try {
        // Clean up previous chart instance
        if (equityChartInstance.current) {
          try {
            equityChartInstance.current.remove();
          } catch (e) {
            // Chart might already be disposed, ignore error
            console.log('Chart already disposed, continuing...');
          }
          equityChartInstance.current = null;
        }

        // Clear the container
        if (equityChartRef.current) {
          equityChartRef.current.innerHTML = '';
        }

        const { createChart, ColorType, LineSeries } = chartLib;

        const chart = createChart(equityChartRef.current, {
          layout: {
            background: { type: ColorType.Solid, color: '#1e1e1e' },
            textColor: '#d1d5db',
          },
          width: equityChartRef.current.clientWidth,
          height: 300,
          grid: {
            vertLines: { color: '#2a2a2a' },
            horzLines: { color: '#2a2a2a' },
          },
        });

        const lineSeries = chart.addSeries(LineSeries, {
          color: '#26a69a',
          lineWidth: 2,
        });

        // Convert data to the correct format for lightweight-charts
        const equityData = results.results.equity_curve
          .filter(point => point.time && point.value != null)
          .map(point => {
            // Handle time - could be ISO string, timestamp, or already a number
            let timeValue;
            if (typeof point.time === 'string') {
              timeValue = Math.floor(new Date(point.time).getTime() / 1000);
            } else if (typeof point.time === 'number') {
              // If already a timestamp, use it (assuming seconds, not milliseconds)
              timeValue = point.time > 1000000000000 ? Math.floor(point.time / 1000) : point.time;
            } else {
              return null;
            }
            
            return {
              time: timeValue,
              value: parseFloat(point.value),
            };
          })
          .filter(point => point !== null);

        if (equityData.length === 0) {
          throw new Error('No valid equity data points');
        }

        lineSeries.setData(equityData);
        equityChartInstance.current = chart;

        // Handle resize
        const handleResize = () => {
          if (equityChartRef.current && chart) {
            chart.applyOptions({
              width: equityChartRef.current.clientWidth,
            });
          }
        };

        window.addEventListener('resize', handleResize);

        // Cleanup function
        return () => {
          window.removeEventListener('resize', handleResize);
          if (equityChartInstance.current) {
            try {
              equityChartInstance.current.remove();
            } catch (e) {
              // Chart might already be disposed, ignore error
            }
            equityChartInstance.current = null;
          }
        };
      } catch (err) {
        console.error('Error initializing equity chart:', err);
        setError(`Error initializing chart: ${err.message}`);
        // Clear the instance on error
        equityChartInstance.current = null;
      }
    }
  }, [results, chartLib]);

  useEffect(() => {
    if (!results || !results.results || !chartLib) return;

    // Initialize drawdown chart
    if (drawdownChartRef.current && results.results.drawdown_curve && results.results.drawdown_curve.length > 0) {
      // Clear any previous errors
      setError(null);
      
      try {
        // Clean up previous chart instance
        if (drawdownChartInstance.current) {
          try {
            drawdownChartInstance.current.remove();
          } catch (e) {
            // Chart might already be disposed, ignore error
            console.log('Chart already disposed, continuing...');
          }
          drawdownChartInstance.current = null;
        }

        // Clear the container
        if (drawdownChartRef.current) {
          drawdownChartRef.current.innerHTML = '';
        }

        const { createChart, ColorType, LineSeries } = chartLib;

        const chart = createChart(drawdownChartRef.current, {
          layout: {
            background: { type: ColorType.Solid, color: '#1e1e1e' },
            textColor: '#d1d5db',
          },
          width: drawdownChartRef.current.clientWidth,
          height: 300,
          grid: {
            vertLines: { color: '#2a2a2a' },
            horzLines: { color: '#2a2a2a' },
          },
        });

        const lineSeries = chart.addSeries(LineSeries, {
          color: '#ef5350',
          lineWidth: 2,
        });

        // Convert data to the correct format for lightweight-charts
        const drawdownData = results.results.drawdown_curve
          .filter(point => point.time && point.value != null)
          .map(point => {
            // Handle time - could be ISO string, timestamp, or already a number
            let timeValue;
            if (typeof point.time === 'string') {
              timeValue = Math.floor(new Date(point.time).getTime() / 1000);
            } else if (typeof point.time === 'number') {
              // If already a timestamp, use it (assuming seconds, not milliseconds)
              timeValue = point.time > 1000000000000 ? Math.floor(point.time / 1000) : point.time;
            } else {
              return null;
            }
            
            return {
              time: timeValue,
              value: parseFloat(point.value),
            };
          })
          .filter(point => point !== null);

        if (drawdownData.length === 0) {
          throw new Error('No valid drawdown data points');
        }

        lineSeries.setData(drawdownData);
        drawdownChartInstance.current = chart;

        // Handle resize
        const handleResize = () => {
          if (drawdownChartRef.current && chart) {
            chart.applyOptions({
              width: drawdownChartRef.current.clientWidth,
            });
          }
        };

        window.addEventListener('resize', handleResize);

        // Cleanup function
        return () => {
          window.removeEventListener('resize', handleResize);
          if (drawdownChartInstance.current) {
            try {
              drawdownChartInstance.current.remove();
            } catch (e) {
              // Chart might already be disposed, ignore error
            }
            drawdownChartInstance.current = null;
          }
        };
      } catch (err) {
        console.error('Error initializing drawdown chart:', err);
        setError(`Error initializing chart: ${err.message}`);
        // Clear the instance on error
        drawdownChartInstance.current = null;
      }
    }
  }, [results, chartLib]);

  if (!results) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="text-gray-400 text-center">No results available</div>
      </div>
    );
  }

  if (!results.results) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="text-red-400 text-center">
          Invalid results format. Expected results.results
        </div>
        <div className="text-gray-400 text-sm mt-2">
          Received: {JSON.stringify(Object.keys(results))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <div className="text-red-400">{error}</div>
      </div>
    );
  }

  const metrics = results.results;

  return (
    <div className="space-y-6">
      {/* Performance Metrics */}
      <div className="bg-gray-800 rounded-lg p-6">
        <h3 className="text-xl font-bold text-white mb-4">Performance Metrics</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Total Return</div>
            <div className={`text-2xl font-bold ${metrics.total_return >= 0 ? 'text-green-400' : 'text-red-400'}`}>
              {metrics.total_return.toFixed(2)}%
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Max Drawdown</div>
            <div className="text-2xl font-bold text-red-400">
              {metrics.max_drawdown.toFixed(2)}%
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Sharpe Ratio</div>
            <div className="text-2xl font-bold text-white">
              {metrics.sharpe_ratio.toFixed(2)}
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Win Rate</div>
            <div className="text-2xl font-bold text-white">
              {metrics.win_rate.toFixed(1)}%
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Final Equity</div>
            <div className="text-xl font-bold text-white">
              ${metrics.final_equity.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Total Trades</div>
            <div className="text-xl font-bold text-white">
              {metrics.total_trades}
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Winning Trades</div>
            <div className="text-xl font-bold text-green-400">
              {metrics.winning_trades}
            </div>
          </div>
          <div className="bg-gray-700 rounded-lg p-4">
            <div className="text-sm text-gray-400 mb-1">Losing Trades</div>
            <div className="text-xl font-bold text-red-400">
              {metrics.losing_trades}
            </div>
          </div>
          
          {/* Total Fees Paid */}
          {metrics.total_fees_paid !== undefined && (
            <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
              <div className="text-sm text-gray-400 mb-1">Total Fees Paid</div>
              <div className="text-xl font-bold text-yellow-400">
                ${metrics.total_fees_paid.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </div>
              {metrics.fees_percentage !== undefined && (
                <div className="text-xs text-gray-500 mt-1">
                  ({metrics.fees_percentage.toFixed(2)}% of initial capital)
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Equity Curve Chart */}
      {metrics.equity_curve && metrics.equity_curve.length > 0 && (
        <div className="bg-gray-800 rounded-lg p-6">
          <h3 className="text-xl font-bold text-white mb-4">Equity Curve</h3>
          <div ref={equityChartRef} className="w-full" style={{ height: '300px' }} />
        </div>
      )}

      {/* Drawdown Chart */}
      {metrics.drawdown_curve && metrics.drawdown_curve.length > 0 && (
        <div className="bg-gray-800 rounded-lg p-6">
          <h3 className="text-xl font-bold text-white mb-4">Drawdown</h3>
          <div ref={drawdownChartRef} className="w-full" style={{ height: '300px' }} />
        </div>
      )}
    </div>
  );
};

export default BacktestResults;

