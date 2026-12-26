import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, View } from 'react-native';

import { loadCredentials } from '@/storage/credentials';

export default function Index() {
  const [ready, setReady] = useState(false);

  useEffect(() => {
    (async () => {
      const creds = await loadCredentials();
      router.replace(creds ? '/dashboard' : '/onboard');
      setReady(true);
    })();
  }, []);

  if (!ready) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" />
      </View>
    );
  }

  return <View style={styles.center} />;
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: 'center', justifyContent: 'center' },
});