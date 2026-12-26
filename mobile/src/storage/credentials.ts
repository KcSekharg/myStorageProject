import * as SecureStore from 'expo-secure-store';

const KEYS = {
  agentId: 'cs_agent_id',
  agentToken: 'cs_agent_token',
  email: 'cs_email',
  onboarded: 'cs_onboarded',
  pendingChallenges: 'cs_challenges',
};

export async function saveCredentials(agentId: string, agentToken: string, email: string) {
  await SecureStore.setItemAsync(KEYS.agentId, agentId);
  await SecureStore.setItemAsync(KEYS.agentToken, agentToken);
  await SecureStore.setItemAsync(KEYS.email, email);
  await SecureStore.setItemAsync(KEYS.onboarded, '1');
}

export async function loadCredentials(): Promise<{
  agentId: string;
  agentToken: string;
  email: string;
} | null> {
  const onboarded = await SecureStore.getItemAsync(KEYS.onboarded);
  if (!onboarded) {
    return null;
  }
  const agentId = await SecureStore.getItemAsync(KEYS.agentId);
  const agentToken = await SecureStore.getItemAsync(KEYS.agentToken);
  const email = await SecureStore.getItemAsync(KEYS.email);
  if (!agentId || !agentToken || !email) {
    return null;
  }
  return { agentId, agentToken, email };
}

export async function clearCredentials() {
  await SecureStore.deleteItemAsync(KEYS.agentId);
  await SecureStore.deleteItemAsync(KEYS.agentToken);
  await SecureStore.deleteItemAsync(KEYS.email);
  await SecureStore.deleteItemAsync(KEYS.onboarded);
}

export async function loadPendingChallenges(): Promise<unknown[]> {
  const raw = await SecureStore.getItemAsync(KEYS.pendingChallenges);
  if (!raw) {
    return [];
  }
  return JSON.parse(raw) as unknown[];
}

export async function savePendingChallenges(challenges: unknown[]) {
  await SecureStore.setItemAsync(KEYS.pendingChallenges, JSON.stringify(challenges));
}