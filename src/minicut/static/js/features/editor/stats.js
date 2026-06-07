import { formatBytes, formatDate } from './utils.js';

function buildStatsRows(stats) {
  return [
    ['name', stats.name],
    ['path', stats.path],
    ['fps', stats.frame_rate !== null ? stats.frame_rate.toFixed(3) : 'n/a'],
    ['duration', `${stats.duration_seconds.toFixed(3)} s`],
    ['resolution', `${stats.width}x${stats.height}`],
    ['codec', stats.codec_name || 'n/a'],
    ['format', stats.format_name || 'n/a'],
    ['size', `${formatBytes(stats.size_bytes)} (${stats.size_bytes} bytes)`],
    ['created', formatDate(stats.created_at)],
    ['modified', formatDate(stats.modified_at)],
  ];
}

export function renderStatsTable(tbody, stats, fallbackText) {
  tbody.innerHTML = '';
  if (!stats) {
    const tr = document.createElement('tr');
    const th = document.createElement('th');
    th.textContent = 'status';
    const td = document.createElement('td');
    td.textContent = fallbackText;
    tr.appendChild(th);
    tr.appendChild(td);
    tbody.appendChild(tr);
    return;
  }

  for (const [key, value] of buildStatsRows(stats)) {
    const tr = document.createElement('tr');
    const th = document.createElement('th');
    const td = document.createElement('td');
    th.textContent = key;
    td.textContent = String(value);
    tr.appendChild(th);
    tr.appendChild(td);
    tbody.appendChild(tr);
  }
}
