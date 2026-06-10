export async function listVideos() {
  const res = await fetch('/api/media/videos', { cache: 'no-store' });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function getMetadata(path) {
  const url = new URL('/api/media/metadata', window.location.origin);
  url.searchParams.set('path', path);
  const res = await fetch(url);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function getMediaStats(path) {
  const url = new URL('/api/media/stats', window.location.origin);
  url.searchParams.set('path', path);
  const res = await fetch(url);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function getProcessedPreview(path) {
  const url = new URL('/api/media/processed-preview', window.location.origin);
  url.searchParams.set('path', path);
  const res = await fetch(url);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function getProcessedVideos(path) {
  const url = new URL('/api/media/processed-videos', window.location.origin);
  url.searchParams.set('path', path);
  const res = await fetch(url);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function deleteProcessedFile(path) {
  const url = new URL('/api/media/processed-file', window.location.origin);
  url.searchParams.set('path', path);
  const res = await fetch(url, { method: 'DELETE' });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function submitProcess(payload) {
  const res = await fetch('/api/jobs/process', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export async function getJob(jobId) {
  const res = await fetch(`/api/jobs/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return await res.json();
}

export function buildMediaFileUrl(path, { cacheBust = false } = {}) {
  const url = new URL('/api/media/file', window.location.origin);
  url.searchParams.set('path', path);
  if (cacheBust) {
    url.searchParams.set('_t', String(Date.now()));
  }
  return url.toString();
}
