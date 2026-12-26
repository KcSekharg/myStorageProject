import * as BackgroundFetch from 'expo-background-fetch';
import * as TaskManager from 'expo-task-manager';

import { runHeartbeatTick } from './heartbeat';

export const BACKGROUND_HEARTBEAT_TASK = 'crowdstorage-mobile-heartbeat';

TaskManager.defineTask(BACKGROUND_HEARTBEAT_TASK, async () => {
  try {
    await runHeartbeatTick();
    return BackgroundFetch.BackgroundFetchResult.NewData;
  } catch {
    return BackgroundFetch.BackgroundFetchResult.Failed;
  }
});

export async function registerBackgroundHeartbeat(): Promise<void> {
  const status = await BackgroundFetch.getStatusAsync();
  if (
    status === BackgroundFetch.BackgroundFetchStatus.Restricted ||
    status === BackgroundFetch.BackgroundFetchStatus.Denied
  ) {
    throw new Error('Background fetch not available — enable in system settings');
  }
  const registered = await TaskManager.isTaskRegisteredAsync(BACKGROUND_HEARTBEAT_TASK);
  if (!registered) {
    await BackgroundFetch.registerTaskAsync(BACKGROUND_HEARTBEAT_TASK, {
      minimumInterval: 15 * 60,
      stopOnTerminate: false,
      startOnBoot: true,
    });
  }
}

export async function unregisterBackgroundHeartbeat(): Promise<void> {
  const registered = await TaskManager.isTaskRegisteredAsync(BACKGROUND_HEARTBEAT_TASK);
  if (registered) {
    await BackgroundFetch.unregisterTaskAsync(BACKGROUND_HEARTBEAT_TASK);
  }
}