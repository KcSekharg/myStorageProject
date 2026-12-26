import { config } from '@/config';

export type RegisterResult = {
  agent_id: string;
  agent_token: string;
};

async function request<T>(
  path: string,
  options: RequestInit & { token?: string } = {},
): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (options.token) {
    headers.Authorization = `Bearer ${options.token}`;
  }
  const res = await fetch(`${config.serverUrl}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${text}`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export async function registerAgent(body: {
  email: string;
  password: string;
  device_fingerprint: string;
  platform: string;
}): Promise<RegisterResult> {
  return request('/api/v1/agents/register', {
    method: 'POST',
    body: JSON.stringify({ ...body, terms_accepted: true }),
  });
}

export async function setAllocation(token: string, allocatedGb: number) {
  return request('/api/v1/agents/me/storage', {
    method: 'PATCH',
    token,
    body: JSON.stringify({ allocated_gb: allocatedGb }),
  });
}

export async function sendHeartbeat(token: string, telemetry: Record<string, unknown>) {
  return request<Record<string, unknown>>('/api/v1/agents/me/heartbeat', {
    method: 'POST',
    token,
    body: JSON.stringify(telemetry),
  });
}

export async function fetchWallet(token: string) {
  return request<Record<string, unknown>>('/api/v1/agents/me/wallet', { token });
}

export async function decommissionAgent(token: string) {
  return request('/api/v1/agents/me/decommission', { method: 'POST', token });
}

export async function fetchAgentProfile(token: string) {
  return request<Record<string, unknown>>('/api/v1/agents/me', { token });
}

export async function rotateAgentToken(token: string) {
  return request<{ agent_token: string; expires_at?: string }>('/api/v1/agents/me/rotate-token', {
    method: 'POST',
    token,
  });
}

export async function downloadBlob(
  token: string,
  relativeUrl: string,
): Promise<ArrayBuffer> {
  const url = relativeUrl.startsWith('http')
    ? relativeUrl
    : `${config.serverUrl}${relativeUrl}`;
  const res = await fetch(url, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) {
    throw new Error(`Blob download ${res.status}`);
  }
  return res.arrayBuffer();
}

export async function enrollInFleet(
  token: string,
  enrollmentToken: string,
  deviceLabel?: string,
) {
  return request<Record<string, unknown>>('/api/v1/agents/me/fleet/enroll', {
    method: 'POST',
    token,
    body: JSON.stringify({
      enrollment_token: enrollmentToken,
      device_label: deviceLabel || null,
    }),
  });
}