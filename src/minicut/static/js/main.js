import { createEditorModule } from './features/editor/editor.js';
import { createJobsModule } from './features/jobs/jobs.js';
import { createWorkspaceModule } from './features/workspace/list.js';

const editor = createEditorModule();
const workspace = createWorkspaceModule({
  onSelect: async (video) => {
    await editor.select(video);
    jobs.updatePreview();
  },
});

const jobs = createJobsModule({
  getOperation: editor.getOperation,
  onJobCompleted: async (latest) => {
    await workspace.load();
    if (latest.state === 'succeeded') {
      await new Promise((resolve) => window.setTimeout(resolve, 500));
      await workspace.load();
    }
    jobs.updatePreview();
  },
});

workspace
  .load()
  .then(() => jobs.updatePreview())
  .catch((err) => {
    const statusEl = document.getElementById('job-status');
    statusEl.textContent = `Failed to load workspace: ${err.message}`;
  });

for (const id of [
  'trim-mode',
  'output-fps',
  'trim-start',
  'trim-duration-seconds',
  'trim-duration-frames',
  'crop-x',
  'crop-y',
  'crop-width',
  'crop-height',
]) {
  const el = document.getElementById(id);
  el.addEventListener('input', () => jobs.updatePreview());
  el.addEventListener('change', () => jobs.updatePreview());
}
