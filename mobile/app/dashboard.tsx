import { router } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { config } from '@/config';
import { getWalletSummary, leaveNetwork, runHeartbeatTick } from '@/services/heartbeat';
import {
  registerBackgroundHeartbeat,
  unregisterBackgroundHeartbeat,
} from '@/services/background';
import { startHostingForegroundIndicator, stopHostingForegroundIndicator } from '@/services/foreground';
import { loadCredentials } from '@/storage/credentials';
import { enrollInFleet } from '@/api/client';

export default function DashboardScreen() {
  const [email, setEmail] = useState('');
  const [wallet, setWallet] = useState<Record<string, unknown> | null>(null);
  const [lastTick, setLastTick] = useState<string>('');
  const [status, setStatus] = useState('');
  const [refreshing, setRefreshing] = useState(false);
  const [enrollmentToken, setEnrollmentToken] = useState('');
  const [fleetStatus, setFleetStatus] = useState('');
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      const w = await getWalletSummary();
      setWallet(w);
      const result = await runHeartbeatTick();
      setLastTick(new Date().toLocaleTimeString());
      setStatus(
        `score ${result.score} · +${result.accrual}¢ · chunks ${result.chunks} · ${result.trustTier}`,
      );
    } catch (e) {
      setStatus(e instanceof Error ? e.message : String(e));
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    (async () => {
      const creds = await loadCredentials();
      if (!creds) {
        router.replace('/onboard');
        return;
      }
      setEmail(creds.email);
      try {
        await registerBackgroundHeartbeat();
      } catch {
        /* foreground interval still runs */
      }
      try {
        await startHostingForegroundIndicator();
      } catch {
        /* Expo Go may not support sticky notification */
      }
      await refresh();
    })();
    intervalRef.current = setInterval(refresh, config.heartbeatIntervalMs);
    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [refresh]);

  async function onLeave() {
    Alert.alert('Leave network?', 'Unvested credits may be forfeited.', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Leave',
        style: 'destructive',
        onPress: async () => {
          await unregisterBackgroundHeartbeat();
          await stopHostingForegroundIndicator();
          await leaveNetwork();
          router.replace('/onboard');
        },
      },
    ]);
  }

  async function onEnrollFleet() {
    const token = enrollmentToken.trim();
    if (token.length < 16) {
      setFleetStatus('Enter a valid enrollment token.');
      return;
    }
    try {
      const creds = await loadCredentials();
      if (!creds) {
        router.replace('/onboard');
        return;
      }
      const device = await enrollInFleet(creds.agentToken, token);
      setFleetStatus(`Enrolled as ${String(device.device_label || 'fleet device')}.`);
      setEnrollmentToken('');
    } catch (e) {
      setFleetStatus(e instanceof Error ? e.message : String(e));
    }
  }

  return (
    <ScrollView
      contentContainerStyle={styles.container}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={refresh} />}
    >
      <Text style={styles.title}>Hosting as</Text>
      <Text style={styles.email}>{email}</Text>
      <Text style={styles.muted}>Server: {config.serverUrl}</Text>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Wallet</Text>
        <Text>Pending: {String(wallet?.pending_cents ?? '—')}¢</Text>
        <Text>Vested: {String(wallet?.vested_cents ?? '—')}¢</Text>
        <Text>Lifetime: {String(wallet?.lifetime_earned_cents ?? '—')}¢</Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Last heartbeat</Text>
        <Text>{lastTick || '—'}</Text>
        <Text style={styles.muted}>{status}</Text>
        <Text style={styles.note}>
          Foreground: every {config.heartbeatIntervalMs / 1000}s. Background: ~15 min (OS limits).
          Chunk downloads run on Wi‑Fi when enabled.
        </Text>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Join company fleet</Text>
        <TextInput
          style={styles.input}
          value={enrollmentToken}
          onChangeText={setEnrollmentToken}
          autoCapitalize="none"
          placeholder="Enrollment token"
        />
        <Pressable style={styles.primary} onPress={onEnrollFleet}>
          <Text style={styles.primaryText}>Enroll device</Text>
        </Pressable>
        {fleetStatus ? <Text style={styles.muted}>{fleetStatus}</Text> : null}
      </View>

      <Pressable style={styles.danger} onPress={onLeave}>
        <Text style={styles.dangerText}>Stop hosting</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 12 },
  title: { fontSize: 14, color: '#666' },
  email: { fontSize: 20, fontWeight: '700' },
  muted: { fontSize: 13, color: '#666' },
  card: {
    backgroundColor: '#f4f4f5',
    borderRadius: 12,
    padding: 16,
    gap: 6,
  },
  cardTitle: { fontSize: 16, fontWeight: '600', marginBottom: 4 },
  note: { fontSize: 12, color: '#555', marginTop: 8 },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
    backgroundColor: '#fff',
  },
  primary: {
    backgroundColor: '#1a5fb4',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  primaryText: { color: '#fff', fontWeight: '600' },
  danger: {
    marginTop: 24,
    borderWidth: 1,
    borderColor: '#c01c28',
    padding: 14,
    borderRadius: 10,
    alignItems: 'center',
  },
  dangerText: { color: '#c01c28', fontWeight: '600' },
});