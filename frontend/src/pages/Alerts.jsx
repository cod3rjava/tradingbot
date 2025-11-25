import { useState, useEffect } from 'react';
import { apiService } from '../services/api';

const Alerts = () => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [testing, setTesting] = useState(false);
  const [webPushSupported, setWebPushSupported] = useState(false);
  const [webPushSubscribed, setWebPushSubscribed] = useState(false);
  const [vapidKey, setVapidKey] = useState(null);

  useEffect(() => {
    loadStatus();
    checkWebPushSupport();
    checkVapidKey();
  }, []);

  const loadStatus = async () => {
    try {
      const data = await apiService.getAlertsStatus();
      setStatus(data);
    } catch (error) {
      console.error('Error loading alerts status:', error);
    } finally {
      setLoading(false);
    }
  };

  const checkWebPushSupport = () => {
    if ('serviceWorker' in navigator && 'PushManager' in window) {
      setWebPushSupported(true);
      checkSubscription();
    }
  };

  const checkVapidKey = async () => {
    try {
      const data = await apiService.getVapidKey();
      setVapidKey(data.vapid_public_key);
    } catch (error) {
      console.error('Error getting VAPID key:', error);
    }
  };

  const checkSubscription = async () => {
    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();
      setWebPushSubscribed(!!subscription);
    } catch (error) {
      console.error('Error checking subscription:', error);
    }
  };

  const subscribeWebPush = async () => {
    try {
      if (!vapidKey) {
        alert('VAPID key not configured. Please set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY in backend .env');
        return;
      }

      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(vapidKey),
      });

      await apiService.subscribeWebPush('default', subscription.toJSON());
      setWebPushSubscribed(true);
      alert('Web Push subscription successful!');
    } catch (error) {
      console.error('Error subscribing to Web Push:', error);
      alert('Failed to subscribe to Web Push: ' + error.message);
    }
  };

  const unsubscribeWebPush = async () => {
    try {
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.getSubscription();
      
      if (subscription) {
        await subscription.unsubscribe();
      }
      
      await apiService.unsubscribeWebPush('default');
      setWebPushSubscribed(false);
      alert('Web Push unsubscribed successfully!');
    } catch (error) {
      console.error('Error unsubscribing from Web Push:', error);
      alert('Failed to unsubscribe from Web Push: ' + error.message);
    }
  };

  const testAlert = async (channel) => {
    setTesting(true);
    try {
      const result = await apiService.testAlert(channel, 'default');
      if (result.success) {
        alert(`Test alert sent! Check ${channel === 'all' ? 'both channels' : channel}.`);
      } else {
        alert('Test alert failed. Check console for details.');
      }
    } catch (error) {
      console.error('Error testing alert:', error);
      alert('Failed to send test alert: ' + error.message);
    } finally {
      setTesting(false);
    }
  };

  // Helper function to convert VAPID key
  const urlBase64ToUint8Array = (base64String) => {
    const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
    const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    for (let i = 0; i < rawData.length; ++i) {
      outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-900 text-white p-6">
        <div className="max-w-4xl mx-auto">
          <div className="text-center">Loading...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white p-6">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold mb-6">Alerts Settings</h1>

        {/* Telegram Alerts */}
        <div className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">Telegram Bot Alerts</h2>
          
          <div className="mb-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-300">Status:</span>
              <span className={`px-3 py-1 rounded ${status?.telegram?.enabled ? 'bg-green-600' : 'bg-gray-600'}`}>
                {status?.telegram?.enabled ? 'Enabled' : 'Disabled'}
              </span>
            </div>
            
            {!status?.telegram?.enabled && (
              <div className="bg-gray-700 rounded p-4 mt-4">
                <p className="text-sm text-gray-300 mb-2">
                  To enable Telegram alerts:
                </p>
                <ol className="list-decimal list-inside text-sm text-gray-400 space-y-1">
                  <li>Create a Telegram bot via @BotFather</li>
                  <li>Get your Chat ID (use @userinfobot)</li>
                  <li>Add to backend/.env:
                    <pre className="bg-gray-900 p-2 rounded mt-2 text-xs">
{`TELEGRAM_ENABLED=true
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id`}
                    </pre>
                  </li>
                  <li>Restart the backend container</li>
                </ol>
              </div>
            )}
          </div>

          <button
            onClick={() => testAlert('telegram')}
            disabled={!status?.telegram?.enabled || testing}
            className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {testing ? 'Sending...' : 'Test Telegram Alert'}
          </button>
        </div>

        {/* Web Push Alerts */}
        <div className="bg-gray-800 rounded-lg p-6 mb-6">
          <h2 className="text-xl font-bold mb-4">Web Push Notifications</h2>
          
          <div className="mb-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-300">Status:</span>
              <span className="px-3 py-1 rounded bg-green-600">
                {webPushSubscribed ? 'Subscribed' : 'Not Subscribed'}
              </span>
            </div>

            {!webPushSupported && (
              <div className="bg-yellow-900 rounded p-4 mt-4">
                <p className="text-sm text-yellow-200">
                  Web Push is not supported in this browser.
                </p>
              </div>
            )}

            {!vapidKey && (
              <div className="bg-gray-700 rounded p-4 mt-4">
                <p className="text-sm text-gray-300 mb-2">
                  VAPID keys not configured. Add to backend/.env:
                </p>
                <pre className="bg-gray-900 p-2 rounded mt-2 text-xs">
{`VAPID_PUBLIC_KEY=your_public_key
VAPID_PRIVATE_KEY=your_private_key
VAPID_SUBJECT=mailto:admin@tradingbot.com`}
                </pre>
                <p className="text-xs text-gray-400 mt-2">
                  Generate keys using: python -m pywebpush generate_keys
                </p>
              </div>
            )}
          </div>

          {webPushSupported && (
            <div className="space-x-4">
              {!webPushSubscribed ? (
                <button
                  onClick={subscribeWebPush}
                  disabled={!vapidKey}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  Subscribe to Web Push
                </button>
              ) : (
                <button
                  onClick={unsubscribeWebPush}
                  className="px-4 py-2 bg-red-600 hover:bg-red-700 rounded"
                >
                  Unsubscribe from Web Push
                </button>
              )}
              
              <button
                onClick={() => testAlert('webpush')}
                disabled={!webPushSubscribed || testing}
                className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {testing ? 'Sending...' : 'Test Web Push Alert'}
              </button>
            </div>
          )}
        </div>

        {/* Test All */}
        <div className="bg-gray-800 rounded-lg p-6">
          <h2 className="text-xl font-bold mb-4">Test All Channels</h2>
          <button
            onClick={() => testAlert('all')}
            disabled={testing}
            className="px-4 py-2 bg-green-600 hover:bg-green-700 rounded disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {testing ? 'Sending...' : 'Test All Alerts'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default Alerts;

