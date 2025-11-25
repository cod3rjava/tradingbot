import { useEffect, useRef, useState } from 'react';
import useTradingStore from '../../stores/useTradingStore';

const TradingViewChart = ({ symbol = 'BTCUSDT' }) => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const { currentPrice } = useTradingStore();
  const [error, setError] = useState(null);
  const [chartLib, setChartLib] = useState(null);

  useEffect(() => {
    // Dynamically import lightweight-charts
    let mounted = true;
    
    import('lightweight-charts')
      .then((module) => {
        if (mounted) {
          setChartLib(module);
          setError(null);
        }
      })
      .catch((err) => {
        console.error('Failed to load lightweight-charts:', err);
        if (mounted) {
          setError('Chart library failed to load');
        }
      });
    
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (!chartContainerRef.current || !chartLib || error) return;

    let chart;
    let lineSeries;
    
    try {
      const { createChart, ColorType, LineSeries } = chartLib;
      
      // Create chart
      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: ColorType.Solid, color: '#1e1e1e' },
          textColor: '#d1d5db',
        },
        width: chartContainerRef.current.clientWidth,
        height: 500,
        grid: {
          vertLines: { color: '#2a2a2a' },
          horzLines: { color: '#2a2a2a' },
        },
        timeScale: {
          timeVisible: true,
          secondsVisible: false,
        },
      });

      // Create line series using the correct API: chart.addSeries(LineSeries)
      lineSeries = chart.addSeries(LineSeries, {
        color: '#26a69a',
        lineWidth: 2,
      });

      chartRef.current = chart;
      seriesRef.current = lineSeries;

      // Generate initial dummy data
      const basePrice = currentPrice ? parseFloat(currentPrice.price) : 50000;
      const data = [];
      const now = Math.floor(Date.now() / 1000);
      
      for (let i = 100; i >= 0; i--) {
        const time = now - i * 60;
        const price = basePrice + (Math.random() - 0.5) * 1000;
        data.push({
          time: time,
          value: price,
        });
      }
      
      if (lineSeries && typeof lineSeries.setData === 'function') {
        lineSeries.setData(data);
      }

      // Handle resize
      const handleResize = () => {
        if (chartContainerRef.current && chart) {
          chart.applyOptions({
            width: chartContainerRef.current.clientWidth,
          });
        }
      };

      window.addEventListener('resize', handleResize);

      // Cleanup
      return () => {
        window.removeEventListener('resize', handleResize);
        if (chart) {
          try {
            chart.remove();
          } catch (e) {
            console.error('Error removing chart:', e);
          }
        }
      };
    } catch (err) {
      console.error('Error creating chart:', err);
      setError('Failed to create chart: ' + err.message);
      if (chart) {
        try {
          chart.remove();
        } catch (e) {
          // Ignore cleanup errors
        }
      }
    }
  }, [chartLib, error, currentPrice]);

  // Update chart with live price data
  useEffect(() => {
    if (!seriesRef.current || !currentPrice) return;

    try {
      const price = parseFloat(currentPrice.price);
      const now = Math.floor(Date.now() / 1000);
      
      if (seriesRef.current && typeof seriesRef.current.update === 'function') {
        seriesRef.current.update({
          time: now,
          value: price,
        });
      }
    } catch (err) {
      console.error('Error updating chart:', err);
    }
  }, [currentPrice]);

  if (error) {
    return (
      <div className="bg-gray-900 rounded-lg p-4">
        <div className="mb-4">
          <h3 className="text-xl font-bold text-white">{symbol} Chart</h3>
        </div>
        <div className="text-red-400 p-4">{error}</div>
        <div className="text-gray-400 text-sm mt-2">
          Chart will be available once the library loads properly.
        </div>
      </div>
    );
  }

  return (
    <div className="bg-gray-900 rounded-lg p-4">
      <div className="mb-4">
        <h3 className="text-xl font-bold text-white">{symbol} Chart</h3>
      </div>
      {!chartLib && (
        <div className="flex items-center justify-center h-[500px]">
          <div className="text-gray-400">Loading chart library...</div>
        </div>
      )}
      <div ref={chartContainerRef} className="w-full" style={{ height: '500px', display: chartLib ? 'block' : 'none' }} />
    </div>
  );
};

export default TradingViewChart;
