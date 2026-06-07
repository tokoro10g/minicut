import { getJob, submitProcess } from '../../shared/api.js';

export function createJobsModule({ getOperation, onJobCompleted }) {
  const processBtn = document.getElementById('process-btn');
  const statusEl = document.getElementById('job-status');
  const previewEl = document.getElementById('operation-preview');

  let activeTimer = null;

  function updatePreview() {
    const op = getOperation();
    previewEl.textContent = op ? JSON.stringify(op, null, 2) : 'Select a video to configure operation';
    processBtn.disabled = !op;
  }

  async function start() {
    const payload = getOperation();
    if (!payload) return;

    processBtn.disabled = true;
    statusEl.textContent = 'Submitting job';

    const job = await submitProcess(payload);
    statusEl.textContent = `Job ${job.id}: ${job.state}`;

    if (activeTimer) window.clearInterval(activeTimer);
    activeTimer = window.setInterval(async () => {
      try {
        const latest = await getJob(job.id);
        statusEl.textContent = `Job ${latest.id}: ${latest.state} - ${latest.message}`;
        if (latest.state === 'succeeded' || latest.state === 'failed') {
          window.clearInterval(activeTimer);
          activeTimer = null;
          processBtn.disabled = false;
          if (latest.result_path) {
            statusEl.textContent += `\nOutput: ${latest.result_path}`;
          }
          if (onJobCompleted) {
            try {
              await onJobCompleted(latest);
            } catch (err) {
              statusEl.textContent += `\nList refresh failed: ${err.message}`;
            }
          }
        }
      } catch (err) {
        window.clearInterval(activeTimer);
        activeTimer = null;
        processBtn.disabled = false;
        statusEl.textContent = `Error polling job: ${err.message}`;
      }
    }, 1000);
  }

  processBtn.addEventListener('click', () => {
    start().catch((err) => {
      processBtn.disabled = false;
      statusEl.textContent = `Job submission failed: ${err.message}`;
    });
  });

  return { updatePreview };
}
