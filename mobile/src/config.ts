const url = process.env.EXPO_PUBLIC_SERVER_URL ?? 'http://127.0.0.1:8000';

export const config = {
  serverUrl: url.replace(/\/$/, ''),
  heartbeatIntervalMs: 60_000,
  wifiOnlyDownloads: true,
  androidForegroundNotification: true,
  tokenRotateDaysBeforeExpiry: 7,
};