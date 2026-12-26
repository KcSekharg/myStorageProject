import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';

import { config } from '@/config';

const CHANNEL_ID = 'crowdstorage-host';
const NOTIFICATION_ID = 'crowdstorage-foreground-host';

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowAlert: false,
    shouldPlaySound: false,
    shouldSetBadge: false,
  }),
});

/** Android: ongoing notification while hosting (dev build). iOS: optional banner. */
export async function startHostingForegroundIndicator(): Promise<void> {
  if (!config.androidForegroundNotification) {
    return;
  }
  if (Platform.OS === 'android') {
    await Notifications.setNotificationChannelAsync(CHANNEL_ID, {
      name: 'CrowdStorage hosting',
      importance: Notifications.AndroidImportance.LOW,
    });
  }
  await Notifications.scheduleNotificationAsync({
    identifier: NOTIFICATION_ID,
    content: {
      title: 'CrowdStorage',
      body: 'Hosting storage — earning monthly bank-style payouts',
      sticky: Platform.OS === 'android',
      priority: Notifications.AndroidNotificationPriority.LOW,
    },
    trigger: null,
  });
}

export async function stopHostingForegroundIndicator(): Promise<void> {
  await Notifications.dismissNotificationAsync(NOTIFICATION_ID);
}