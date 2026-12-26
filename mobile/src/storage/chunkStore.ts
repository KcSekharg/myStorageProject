import * as Crypto from 'expo-crypto';
import * as FileSystem from 'expo-file-system';

import { config } from '@/config';

const CHUNK_DIR = `${FileSystem.documentDirectory}chunks/`;

async function ensureDir() {
  const info = await FileSystem.getInfoAsync(CHUNK_DIR);
  if (!info.exists) {
    await FileSystem.makeDirectoryAsync(CHUNK_DIR, { intermediates: true });
  }
}

function chunkPath(assignmentId: string) {
  return `${CHUNK_DIR}${assignmentId}.bin`;
}

export async function syncAssignments(
  token: string,
  assignments: Array<Record<string, unknown>>,
): Promise<number> {
  await ensureDir();
  let n = 0;
  for (const item of assignments) {
    const assignmentId = String(item.assignment_id);
    const sizeBytes = Number(item.size_bytes ?? 0);
    const path = chunkPath(assignmentId);
    const info = await FileSystem.getInfoAsync(path);
    if (!info.exists || (info.size ?? 0) !== sizeBytes) {
      let url = String(item.download_url ?? '');
      if (url.startsWith('/')) {
        url = `${config.serverUrl}${url}`;
      }
      const tmp = `${path}.part`;
      await FileSystem.downloadAsync(url, tmp, {
        headers: { Authorization: `Bearer ${token}` },
      });
      await FileSystem.moveAsync({ from: tmp, to: path });
    }
    n += 1;
  }
  return n;
}

async function readSlice(path: string, offset: number, length: number): Promise<Uint8Array> {
  const base64 = await FileSystem.readAsStringAsync(path, {
    encoding: FileSystem.EncodingType.Base64,
  });
  const all = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  return all.subarray(offset, offset + length);
}

export async function answerChallenges(
  challenges: Array<Record<string, unknown>>,
): Promise<Array<{ challenge_id: string; response_digest: string }>> {
  const answers: Array<{ challenge_id: string; response_digest: string }> = [];
  for (const ch of challenges) {
    const assignmentId = String(ch.assignment_id);
    const path = chunkPath(assignmentId);
    const info = await FileSystem.getInfoAsync(path);
    if (!info.exists) {
      continue;
    }
    const offset = Number(ch.byte_offset);
    const length = Number(ch.byte_length);
    const nonce = String(ch.nonce);
    const slice = await readSlice(path, offset, length);
    let binary = nonce;
    for (let i = 0; i < slice.length; i++) {
      binary += String.fromCharCode(slice[i]);
    }
    const digest = await Crypto.digestStringAsync(
      Crypto.CryptoDigestAlgorithm.SHA256,
      binary,
    );
    answers.push({
      challenge_id: String(ch.challenge_id),
      response_digest: digest,
    });
  }
  return answers;
}