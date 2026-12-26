const { withAndroidManifest, AndroidConfig } = require('@expo/config-plugins');

/** Adds dataSync foreground service type for Android 14+ (requires dev build). */
module.exports = function withAndroidForegroundService(config) {
  return withAndroidManifest(config, (cfg) => {
    const app = cfg.modResults.manifest.application?.[0];
    if (!app) {
      return cfg;
    }
    const services = app.service ?? [];
    const name = 'expo.modules.taskManager.TaskService';
    const existing = services.find((s) => s.$?.['android:name'] === name);
    if (existing) {
      existing.$['android:foregroundServiceType'] = 'dataSync';
    }
    app.service = services;
    return cfg;
  });
};