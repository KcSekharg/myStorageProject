import * as Battery from 'expo-battery';
import * as Device from 'expo-device';
import * as FileSystem from 'expo-file-system';
import * as Network from 'expo-network';

export async function deviceFingerprint(): Promise<string> {
  const model = Device.modelName ?? 'unknown';
  const os = `${Device.osName ?? 'os'} ${Device.osVersion ?? ''}`;
  return `${model}-${os}`.trim();
}

export async function platformLabel(): Promise<string> {
  const os = Device.osName?.toLowerCase() ?? '';
  if (os.includes('ios')) {
    return `iOS ${Device.osVersion ?? ''}`;
  }
  if (os.includes('android')) {
    return `Android ${Device.osVersion ?? ''}`;
  }
  return Device.osName ?? 'mobile';
}

async function storageStats(): Promise<{ freeGb: number; totalGb: number }> {
  const free = await FileSystem.getFreeDiskStorageAsync();
  const total = await FileSystem.getTotalDiskCapacityAsync();
  return {
    freeGb: free / 1024 ** 3,
    totalGb: total / 1024 ** 3,
  };
}

async function geoFromIp(): Promise<{ ip: string | null; region: string }> {
  try {
    const ipRes = await fetch('https://api.ipify.org?format=json');
    const { ip } = (await ipRes.json()) as { ip: string };
    const geoRes = await fetch(`https://ipapi.co/${ip}/json/`);
    const data = (await geoRes.json()) as Record<string, string>;
    const country = data.country_code ?? '';
    const continent = data.continent_code ?? '';
    let region = 'unknown';
    if (country === 'IN') {
      region = 'ap-south';
    } else if (continent === 'EU') {
      region = 'eu-west';
    } else if (country === 'US' || country === 'CA') {
      region = parseFloat(data.longitude ?? '0') > -100 ? 'us-east' : 'us-west';
    } else if (['SG', 'AU', 'JP', 'KR'].includes(country)) {
      region = 'ap-southeast';
    }
    return { ip, region };
  } catch {
    return { ip: null, region: 'unknown' };
  }
}

export async function collectTelemetry(): Promise<Record<string, unknown>> {
  const { freeGb, totalGb } = await storageStats();
  let batteryPercent: number | null = null;
  let charging: boolean | null = null;
  try {
    const level = await Battery.getBatteryLevelAsync();
    batteryPercent = Math.round(level * 1000) / 10;
    const state = await Battery.getBatteryStateAsync();
    charging = state === Battery.BatteryState.CHARGING;
  } catch {
    /* simulator */
  }

  const network = await Network.getNetworkStateAsync();
  const onWifi = network.type === Network.NetworkStateType.WIFI;
  const networkType = network.type ?? 'unknown';

  const { ip, region } = await geoFromIp();

  return {
    battery_percent: batteryPercent,
    battery_charging: charging,
    storage_free_gb: Math.round(freeGb * 100) / 100,
    storage_total_gb: Math.round(totalGb * 100) / 100,
    latency_ms: null,
    download_mbps: null,
    upload_mbps: null,
    public_ip: ip,
    region,
    network_type: networkType,
    on_wifi: onWifi,
    permissions: {
      storage: true,
      network_metrics: true,
      location_region: true,
      background_sync: true,
    },
    proof_responses: [],
  };
}