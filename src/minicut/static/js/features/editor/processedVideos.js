import { buildMediaFileUrl, deleteProcessedFile, getProcessedVideos } from '../../shared/api.js';
import { formatBytes, formatDate } from './utils.js';
import { renderStatsTable } from './stats.js';

export function createProcessedVideosController({
  processedListBody,
  processedStatsTable,
  processedPreviewStatusEl,
  processedPreviewVideoEl,
}) {
  let sourcePath = null;
  let selectedProcessedPath = null;
  let processedVideos = [];

  function setProcessedPreview(stats) {
    if (!stats) {
      selectedProcessedPath = null;
      processedPreviewStatusEl.textContent = 'No processed video selected';
      processedPreviewVideoEl.pause();
      processedPreviewVideoEl.removeAttribute('src');
      processedPreviewVideoEl.load();
      processedPreviewVideoEl.classList.add('hidden');
      renderStatsTable(processedStatsTable, null, 'None');
      return;
    }

    selectedProcessedPath = stats.path;
    processedPreviewStatusEl.textContent = `Previewing ${stats.name}`;
    processedPreviewVideoEl.src = buildMediaFileUrl(stats.path, { cacheBust: true });
    processedPreviewVideoEl.classList.remove('hidden');
    renderStatsTable(processedStatsTable, stats, 'None');
  }

  function renderProcessedList() {
    processedListBody.innerHTML = '';
    if (processedVideos.length === 0) {
      const row = document.createElement('tr');
      const cell = document.createElement('td');
      cell.colSpan = 6;
      cell.textContent = 'No processed videos found';
      row.appendChild(cell);
      processedListBody.appendChild(row);
      setProcessedPreview(null);
      return;
    }

    for (const item of processedVideos) {
      const row = document.createElement('tr');
      if (item.path === selectedProcessedPath) {
        row.classList.add('processed-row-active');
      }

      const cells = [
        item.name,
        item.frame_rate !== null ? item.frame_rate.toFixed(3) : 'n/a',
        `${item.duration_seconds.toFixed(3)} s`,
        formatBytes(item.size_bytes),
        formatDate(item.modified_at),
      ];

      for (const value of cells) {
        const td = document.createElement('td');
        td.textContent = value;
        row.appendChild(td);
      }

      const actionTd = document.createElement('td');
      const actions = document.createElement('div');
      actions.className = 'row-actions';

      const previewBtn = document.createElement('button');
      previewBtn.type = 'button';
      previewBtn.className = 'btn-secondary';
      previewBtn.textContent = 'Preview';
      previewBtn.addEventListener('click', () => {
        setProcessedPreview(item);
        renderProcessedList();
      });

      const openLink = document.createElement('a');
      openLink.className = 'text-link';
      openLink.href = buildMediaFileUrl(item.path, { cacheBust: true });
      openLink.target = '_blank';
      openLink.rel = 'noopener noreferrer';
      openLink.textContent = 'Open';

      const deleteBtn = document.createElement('button');
      deleteBtn.type = 'button';
      deleteBtn.className = 'btn-danger';
      deleteBtn.textContent = 'Delete';
      deleteBtn.addEventListener('click', async () => {
        const ok = window.confirm(`Delete ${item.name}?`);
        if (!ok) return;

        deleteBtn.disabled = true;
        try {
          await deleteProcessedFile(item.path);
          await refresh();
        } catch (err) {
          processedPreviewStatusEl.textContent = `Delete failed: ${err.message}`;
        } finally {
          deleteBtn.disabled = false;
        }
      });

      actions.appendChild(previewBtn);
      actions.appendChild(openLink);
      actions.appendChild(deleteBtn);
      actionTd.appendChild(actions);
      row.appendChild(actionTd);
      processedListBody.appendChild(row);
    }
  }

  async function refresh() {
    if (!sourcePath) return;

    processedVideos = await getProcessedVideos(sourcePath);
    if (selectedProcessedPath) {
      const selected = processedVideos.find((item) => item.path === selectedProcessedPath);
      if (selected) {
        setProcessedPreview(selected);
      } else if (processedVideos.length > 0) {
        setProcessedPreview(processedVideos[0]);
      } else {
        setProcessedPreview(null);
      }
    } else if (processedVideos.length > 0) {
      setProcessedPreview(processedVideos[0]);
    }

    renderProcessedList();
  }

  function setSourcePath(nextSourcePath) {
    sourcePath = nextSourcePath;
    selectedProcessedPath = null;
  }

  function init() {
    setProcessedPreview(null);
    renderProcessedList();
  }

  return {
    init,
    setSourcePath,
    refresh,
  };
}
