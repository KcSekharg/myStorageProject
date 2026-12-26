import * as Network from 'expo-network';

import { decommissionAgent, fetchAgentProfile, fetchWallet, rotateAgentToken, sendHeartbeat } from '@/api/client';
import { config } from '@/config';
import { answerChallenges, syncAssignments } from '@/storage/chunkStore';
import {
  clearCredentials,
  loadCredentials,
  loadPendingChallenges,
  savePendingChallenges,
  saveCredentials,
} from '@/storage/credentials';

import { collectTelemetry } from './telemetry';

export type HeartbeatTickResult = {
  score?: number;
  accrual?: number;
  chunks?: number;
  trustTier?: string;
};

async function maybeRotateToken(): Promise<string> {
  const creds = await loadCredentials();
  if (!creds) {
    throw new Error('Not onboarded');
  }
  let token = creds.agentToken;
  const me = await fetchAgentProfile(token);
  const exp = me.token_expires_at as string | undefined;
  if (!exp) {
    return token;
  }
  const daysLeft = (new Date(exp).getTime() - Date.now()) / 86400000;
  if (daysLeft <= config.tokenRotateDaysBeforeExpiry) {
    const rot = await rotateAgentToken(token);
    token = rot.agent_token;
    await saveCredentials(creds.agentId, token, creds.email);
  }
  return token;
}

export async function runHeartbeatTick(): Promise<HeartbeatTickResult> {
  const creds = await loadCredentials();
  if (!creds) {
    throw new Error('Not onboarded');
  }
  const agentToken = await maybeRotateToken();

  const pending = (await loadPendingChallenges()) as Array<Record<string, unknown>>;
  const telemetry = await collectTelemetry();
  telemetry.proof_responses = await answerChallenges(pending);

  const resp = await sendHeartbeat(agentToken, telemetry);

  const assignments = (resp.assignments as Array<Record<string, unknown>>) ?? [];
  let chunks = 0;
  if (assignments.length > 0) {
    const net = await Network.getNetworkStateAsync();
    const wifiOk = net.type === Network.NetworkStateType.WIFI;
    if (!config.wifiOnlyDownloads || wifiOk) {
      chunks = await syncAssignments(agentToken, assignments);
    }
  }

  const challenges = Array.isArray(resp.challenges)
    ? resp.challenges
    : [];
  await savePendingChallenges(challenges);

  return {
    score: Number(resp.score_snapshot ?? 0),
    accrual: Number(resp.accrual_cents_this_tick ?? 0),
    chunks,
    trustTier: String(resp.trust_tier ?? ''),
  };
}

export async function getWalletSummary() {
  const creds = await loadCredentials();
  if (!creds) {
    return null;
  }
  return fetchWallet(creds.agentToken);
}

export async function leaveNetwork() {
  const creds = await loadCredentials();
  if (creds) {
    await decommissionAgent(creds.agentToken);
  }
  await clearCredentials();
}