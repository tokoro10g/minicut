import { buildMediaFileUrl, getMediaStats } from '../../shared/api.js';
import { createCropStageController } from './cropStage.js';
import { createProcessedVideosController } from './processedVideos.js';
import { renderStatsTable } from './stats.js';

export function createEditorModule() {
  const player = document.getElementById('video-player');
  const cropOverlay = document.getElementById('crop-overlay');
  const cropBox = document.getElementById('crop-box');
  const playToggleBtn = document.getElementById('video-play-toggle');
  const videoScrub = document.getElementById('video-scrub');
  const videoTime = document.getElementById('video-time');

  const originalStatsTable = document.querySelector('#original-stats-table tbody');
  const processedStatsTable = document.querySelector('#processed-stats-table tbody');
  const processedListBody = document.getElementById('processed-list-body');

  const previewTrimBtn = document.getElementById('preview-trim-btn');
  const seekBeginBtn = document.getElementById('seek-begin-btn');
  const seekEndBtn = document.getElementById('seek-end-btn');
  const previewStatusEl = document.getElementById('trim-preview-status');
  const processedPreviewStatusEl = document.getElementById('processed-preview-status');
  const processedPreviewVideoEl = document.getElementById('processed-preview-video');

  const trimStart = document.getElementById('trim-start');
  const trimDurationSeconds = document.getElementById('trim-duration-seconds');
  const durationSecondsLabel = document.getElementById('duration-seconds-label');
  const trimMode = document.getElementById('trim-mode');
  const outputFps = document.getElementById('output-fps');
  const trimDurationFrames = document.getElementById('trim-duration-frames');
  const durationFramesLabel = document.getElementById('duration-frames-label');
  const trimModeHint = document.getElementById('trim-mode-hint');
  const cropX = document.getElementById('crop-x');
  const cropY = document.getElementById('crop-y');
  const cropWidth = document.getElementById('crop-width');
  const cropHeight = document.getElementById('crop-height');

  let current = null;
  let selectedDurationSeconds = 0;
  let previewEndTime = null;

  const cropStage = createCropStageController({
    player,
    cropOverlay,
    cropBox,
    playToggleBtn,
    videoScrub,
    videoTime,
    cropInputs: { cropX, cropY, cropWidth, cropHeight },
  });

  const processedVideos = createProcessedVideosController({
    processedListBody,
    processedStatsTable,
    processedPreviewStatusEl,
    processedPreviewVideoEl,
  });

  function getSafeFps() {
    const fps = Number(outputFps.value);
    return Number.isFinite(fps) && fps > 0 ? fps : 24;
  }

  function syncModeVisibility() {
    const isFramesMode = trimMode.value === 'frames';

    durationSecondsLabel.classList.toggle('hidden', isFramesMode);
    durationFramesLabel.classList.toggle('hidden', !isFramesMode);

    trimDurationSeconds.disabled = isFramesMode;
    trimDurationFrames.disabled = !isFramesMode;

    trimModeHint.textContent = isFramesMode
      ? 'Frames mode: duration uses frame count at the selected Output FPS.'
      : 'Seconds mode: duration uses seconds; output FPS still controls processed video frame rate.';
  }

  function syncDurationOnModeSwitch(nextMode) {
    const fps = getSafeFps();
    if (nextMode === 'frames') {
      const seconds = Number(trimDurationSeconds.value);
      if (Number.isFinite(seconds) && seconds > 0) {
        trimDurationFrames.value = String(Math.max(1, Math.round(seconds * fps)));
      }
      return;
    }

    const frames = Number(trimDurationFrames.value);
    if (Number.isFinite(frames) && frames > 0) {
      trimDurationSeconds.value = (frames / fps).toFixed(3);
    }
  }

  function getTrimWindowSeconds() {
    const start = Number(trimStart.value);
    const fps = Number(outputFps.value);

    if (!Number.isFinite(start) || start < 0) {
      throw new Error('Trim begin must be a non-negative second value');
    }
    if (!Number.isFinite(fps) || fps <= 0) {
      throw new Error('Output FPS must be greater than 0');
    }

    let durationSeconds;
    if (trimMode.value === 'frames') {
      const frames = Number(trimDurationFrames.value);
      if (!Number.isFinite(frames) || frames <= 0) {
        throw new Error('Duration (frame) must be greater than 0');
      }
      durationSeconds = frames / fps;
    } else {
      durationSeconds = Number(trimDurationSeconds.value);
      if (!Number.isFinite(durationSeconds) || durationSeconds <= 0) {
        throw new Error('Duration (s) must be greater than 0');
      }
    }

    return {
      start,
      end: start + durationSeconds,
    };
  }

  function stopPreview() {
    previewEndTime = null;
    previewTrimBtn.textContent = 'Preview Trim Range';
    if (!player.paused) {
      player.pause();
    }
  }

  function onTimeUpdate() {
    cropStage.syncPlaybackUi();
    if (previewEndTime === null) return;
    if (player.currentTime >= previewEndTime) {
      player.pause();
      previewEndTime = null;
      previewTrimBtn.textContent = 'Preview Trim Range';
      previewStatusEl.textContent = 'Preview complete';
    }
  }

  async function previewRange() {
    if (!current) {
      previewStatusEl.textContent = 'Select a video first';
      return;
    }

    try {
      const window = getTrimWindowSeconds();
      if (window.start >= selectedDurationSeconds) {
        previewStatusEl.textContent = 'Trim begin is outside video duration';
        return;
      }

      const safeEnd = Math.min(window.end, selectedDurationSeconds);
      if (safeEnd <= window.start) {
        previewStatusEl.textContent = 'Trim range is empty after clamping to video duration';
        return;
      }

      previewEndTime = safeEnd;
      player.currentTime = window.start;
      await player.play();

      previewTrimBtn.textContent = 'Stop Preview';
      previewStatusEl.textContent = `Previewing ${window.start.toFixed(2)}s to ${safeEnd.toFixed(2)}s`;
    } catch (err) {
      previewEndTime = null;
      previewTrimBtn.textContent = 'Preview Trim Range';
      previewStatusEl.textContent = `Preview error: ${err.message}`;
    }
  }

  function seekToBoundary(boundary) {
    if (!current) {
      previewStatusEl.textContent = 'Select a video first';
      return;
    }

    try {
      const window = getTrimWindowSeconds();
      if (window.start >= selectedDurationSeconds) {
        previewStatusEl.textContent = 'Trim begin is outside video duration';
        return;
      }

      const safeEnd = Math.min(window.end, selectedDurationSeconds);
      if (safeEnd <= window.start) {
        previewStatusEl.textContent = 'Trim range is empty after clamping to video duration';
        return;
      }

      stopPreview();
      const seekTime = boundary === 'begin' ? window.start : safeEnd;
      player.currentTime = seekTime;
      previewStatusEl.textContent = `Seeked to ${boundary} (${seekTime.toFixed(2)}s)`;
    } catch (err) {
      previewStatusEl.textContent = `Seek error: ${err.message}`;
    }
  }

  previewTrimBtn.addEventListener('click', () => {
    if (previewEndTime !== null) {
      stopPreview();
      previewStatusEl.textContent = 'Preview stopped';
      return;
    }
    previewRange();
  });

  trimMode.addEventListener('change', () => {
    syncDurationOnModeSwitch(trimMode.value);
    syncModeVisibility();
  });

  seekBeginBtn.addEventListener('click', () => seekToBoundary('begin'));
  seekEndBtn.addEventListener('click', () => seekToBoundary('end'));
  playToggleBtn.addEventListener('click', async () => {
    if (!current) {
      previewStatusEl.textContent = 'Select a video first';
      return;
    }
    await cropStage.togglePlay();
  });

  videoScrub.addEventListener('input', () => {
    if (!current) {
      return;
    }
    cropStage.scrubTo(videoScrub.value);
  });

  player.addEventListener('timeupdate', onTimeUpdate);

  async function select(video) {
    current = video;
    player.src = buildMediaFileUrl(video.path, { cacheBust: true });
    player.controls = false;

    const originalStats = await getMediaStats(video.path);
    cropStage.setSourceDimensions(originalStats.width, originalStats.height);
    selectedDurationSeconds = originalStats.duration_seconds;
    stopPreview();
    previewStatusEl.textContent = 'Preview idle';

    trimStart.value = '0';
    const defaultDurationSeconds = Math.min(4, originalStats.duration_seconds);
    trimDurationSeconds.value = String(Math.max(0.1, defaultDurationSeconds));
    outputFps.value = outputFps.value || '24';
    trimDurationFrames.value = String(
      Math.max(1, Math.round(Number(trimDurationSeconds.value) * Number(outputFps.value || '24'))),
    );

    cropX.value = '0';
    cropY.value = '0';
    cropWidth.value = String(originalStats.width);
    cropHeight.value = String(originalStats.height);
    cropStage.setCropToFullFrame(originalStats.width, originalStats.height);

    renderStatsTable(originalStatsTable, originalStats, 'Select a video');
    processedVideos.setSourcePath(current.path);
    await processedVideos.refresh();
    syncModeVisibility();
  }

  function getOperation() {
    if (!current) return null;
    const payload = {
      source_path: current.path,
      output_fps: Number(outputFps.value),
      crop: cropStage.getCropRect(),
    };

    if (trimMode.value === 'frames') {
      payload.trim_frames = {
        start_seconds: Number(trimStart.value),
        duration_frames: Number(trimDurationFrames.value),
      };
    } else {
      payload.trim = {
        start_seconds: Number(trimStart.value),
        duration_seconds: Number(trimDurationSeconds.value),
      };
    }

    return payload;
  }

  syncModeVisibility();
  renderStatsTable(originalStatsTable, null, 'Select a video');
  cropStage.init();
  processedVideos.init();

  return {
    select,
    getOperation,
    hasSelection: () => current !== null,
  };
}
