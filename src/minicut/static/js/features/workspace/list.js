import { listVideos } from '../../shared/api.js';

export function createWorkspaceModule({ onSelect }) {
  const listEl = document.getElementById('video-list');
  const refreshBtn = document.getElementById('refresh-videos');
  const sortEl = document.getElementById('workspace-sort');
  const sortDirectionEl = document.getElementById('workspace-sort-direction');
  let selectedPath = null;
  let allVideos = [];

  function normalizePath(path) {
    if (typeof path !== 'string') {
      return '';
    }
    return path.trim().replaceAll('\\', '/').replace(/\/+$/g, '');
  }

  function applySelectionStyles() {
    const normalizedSelectedPath = normalizePath(selectedPath);
    for (const item of listEl.querySelectorAll('li[data-video-path]')) {
      const isActive = normalizePath(item.dataset.videoPath) === normalizedSelectedPath;
      item.classList.toggle('active', isActive);
      const nameEl = item.querySelector('.video-name');
      if (nameEl) {
        nameEl.classList.toggle('video-name-active', isActive);
      }
    }
  }

  function setSelected(videoOrPath) {
    if (!videoOrPath) {
      selectedPath = null;
    } else if (typeof videoOrPath === 'string') {
      selectedPath = videoOrPath;
    } else {
      selectedPath = videoOrPath.path;
    }
    applySelectionStyles();
  }

  function getProcessedCount(video) {
    return Number.isFinite(video.processed_count) ? video.processed_count : 0;
  }

  function sortVideos(videos) {
    const sortMode = sortEl?.value || 'processed';
    const direction = sortDirectionEl?.value || 'asc';
    const multiplier = direction === 'desc' ? -1 : 1;
    const sorted = [...videos];
    if (sortMode === 'processed') {
      sorted.sort((a, b) => {
        const diff = getProcessedCount(a) - getProcessedCount(b);
        if (diff !== 0) return diff * multiplier;
        return a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }) * multiplier;
      });
      return sorted;
    }

    sorted.sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }) * multiplier);
    return sorted;
  }

  function renderList(videos) {
    listEl.innerHTML = '';

    const normalizedSelectedPath = normalizePath(selectedPath);
    const selectedVideo = videos.find((video) => normalizePath(video.path) === normalizedSelectedPath);
    if (selectedVideo) {
      selectedPath = selectedVideo.path;
    }

    const ordered = sortVideos(videos);

    for (const video of ordered) {
      const li = document.createElement('li');
      li.dataset.videoPath = video.path;
      const count = getProcessedCount(video);

      const nameSpan = document.createElement('span');
      nameSpan.className = 'video-name';
      nameSpan.textContent = video.name;
      if (count === 0) {
        nameSpan.classList.add('video-name-zero');
      }

      const countSpan = document.createElement('span');
      countSpan.textContent = ` (${count})`;

      li.appendChild(nameSpan);
      li.appendChild(countSpan);
      li.addEventListener('click', async () => {
        setSelected(video.path);
        await onSelect(video);
      });
      listEl.appendChild(li);
    }

    applySelectionStyles();

    if (ordered.length === 0) {
      const li = document.createElement('li');
      li.textContent = 'No video files found in workspace';
      li.style.cursor = 'default';
      listEl.appendChild(li);
    }
  }

  function rerender() {
    renderList(allVideos);
  }

  async function load() {
    allVideos = await listVideos();
    rerender();
  }

  refreshBtn.addEventListener('click', () => {
    load().catch((err) => alert(err.message));
  });

  if (sortEl) {
    sortEl.addEventListener('change', rerender);
  }
  if (sortDirectionEl) {
    sortDirectionEl.addEventListener('change', rerender);
  }

  return { load, setSelected };
}
