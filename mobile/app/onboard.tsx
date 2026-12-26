import { router } from 'expo-router';
import { useState } from 'react';
import {
  Alert,
  Pressable,
  ScrollView,
  StyleSheet,
  Switch,
  Text,
  TextInput,
  View,
} from 'react-native';
import * as FileSystem from 'expo-file-system';

import { registerAgent, setAllocation } from '@/api/client';
import { config } from '@/config';
import { saveCredentials } from '@/storage/credentials';
import { deviceFingerprint, platformLabel } from '@/services/telemetry';

export default function OnboardScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [allocateGb, setAllocateGb] = useState('20');
  const [terms, setTerms] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!terms) {
      Alert.alert('Terms', 'Accept terms to continue.');
      return;
    }
    const gb = parseFloat(allocateGb);
    if (!email || password.length < 8 || !gb || gb <= 0) {
      Alert.alert('Invalid input', 'Email, password (8+ chars), and GB required.');
      return;
    }
    setBusy(true);
    try {
      const free = await FileSystem.getFreeDiskStorageAsync();
      const freeGb = free / 1024 ** 3;
      if (gb > freeGb * 0.9) {
        Alert.alert('Storage', `Allocation too high (~${freeGb.toFixed(1)} GB free).`);
        setBusy(false);
        return;
      }
      const reg = await registerAgent({
        email: email.trim(),
        password,
        device_fingerprint: await deviceFingerprint(),
        platform: await platformLabel(),
      });
      await setAllocation(reg.agent_token, gb);
      await saveCredentials(reg.agent_id, reg.agent_token, email.trim());
      router.replace('/dashboard');
    } catch (e) {
      Alert.alert('Setup failed', e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <ScrollView contentContainerStyle={styles.container}>
      <Text style={styles.label}>Server</Text>
      <Text style={styles.hint}>{config.serverUrl}</Text>
      <Text style={styles.note}>Set EXPO_PUBLIC_SERVER_URL in mobile/.env</Text>

      <Text style={styles.label}>Email</Text>
      <TextInput
        style={styles.input}
        autoCapitalize="none"
        keyboardType="email-address"
        value={email}
        onChangeText={setEmail}
      />

      <Text style={styles.label}>Password (min 8)</Text>
      <TextInput
        style={styles.input}
        secureTextEntry
        value={password}
        onChangeText={setPassword}
      />

      <Text style={styles.label}>Share storage (GB)</Text>
      <TextInput
        style={styles.input}
        keyboardType="decimal-pad"
        value={allocateGb}
        onChangeText={setAllocateGb}
      />

      <View style={styles.row}>
        <Text style={styles.label}>I accept host terms (7-day uptime, monthly payout)</Text>
        <Switch value={terms} onValueChange={setTerms} />
      </View>

      <Pressable style={[styles.button, busy && styles.disabled]} onPress={submit} disabled={busy}>
        <Text style={styles.buttonText}>{busy ? 'Setting up…' : 'Start hosting'}</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 20, gap: 8 },
  label: { fontSize: 16, fontWeight: '600', marginTop: 12 },
  hint: { fontSize: 14, color: '#333' },
  note: { fontSize: 12, color: '#666', marginBottom: 8 },
  input: {
    borderWidth: 1,
    borderColor: '#ccc',
    borderRadius: 8,
    padding: 12,
    fontSize: 16,
  },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 16 },
  button: {
    marginTop: 24,
    backgroundColor: '#1a5fb4',
    padding: 16,
    borderRadius: 10,
    alignItems: 'center',
  },
  disabled: { opacity: 0.6 },
  buttonText: { color: '#fff', fontSize: 17, fontWeight: '600' },
});