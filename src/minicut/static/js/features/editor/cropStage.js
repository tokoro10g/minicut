import { clamp } from './utils.js';

export function createCropStageController({
  player,
  cropOverlay,
  cropBox,
  playToggleBtn,
  videoScrub,
  videoTime,
  cropInputs,
}) {
  const { cropX, cropY, cropWidth, cropHeight } = cropInputs;

  let sourceVideoWidth = 0;
  let sourceVideoHeight = 0;
  let suppressCropInputSync = false;
  let pointerState = null;

  const cropSourceRect = { x: 0, y: 0, width: 1, height: 1 };

  function isVideoReady() {
    return player.videoWidth > 0 && player.videoHeight > 0 && player.clientWidth > 0 && player.clientHeight > 0;
  }

  function getDisplaySize() {
    return {
      width: Math.max(1, player.clientWidth),
      height: Math.max(1, player.clientHeight),
    };
  }

  function getContentBounds() {
    const { width: displayWidth, height: displayHeight } = getDisplaySize();
    const videoWidth = sourceVideoWidth || player.videoWidth || 1;
    const videoHeight = sourceVideoHeight || player.videoHeight || 1;

    const scale = Math.min(displayWidth / videoWidth, displayHeight / videoHeight);
    const width = Math.max(1, videoWidth * scale);
    const height = Math.max(1, videoHeight * scale);
    const left = (displayWidth - width) / 2;
    const top = (displayHeight - height) / 2;

    return {
      left,
      top,
      width,
      height,
      right: left + width,
      bottom: top + height,
    };
  }

  function sourceToDisplay(rect) {
    const bounds = getContentBounds();
    const vw = sourceVideoWidth || player.videoWidth || 1;
    const vh = sourceVideoHeight || player.videoHeight || 1;
    const sx = bounds.width / vw;
    const sy = bounds.height / vh;
    return {
      x: bounds.left + rect.x * sx,
      y: bounds.top + rect.y * sy,
      width: rect.width * sx,
      height: rect.height * sy,
    };
  }

  function displayToSource(rect) {
    const bounds = getContentBounds();
    const vw = sourceVideoWidth || player.videoWidth || 1;
    const vh = sourceVideoHeight || player.videoHeight || 1;
    const sx = vw / bounds.width;
    const sy = vh / bounds.height;

    const x = clamp(rect.x - bounds.left, 0, bounds.width);
    const y = clamp(rect.y - bounds.top, 0, bounds.height);
    const width = clamp(rect.width, 1, bounds.width - x);
    const height = clamp(rect.height, 1, bounds.height - y);

    return {
      x: Math.round(x * sx),
      y: Math.round(y * sy),
      width: Math.round(width * sx),
      height: Math.round(height * sy),
    };
  }

  function updateCropInputsFromSource() {
    suppressCropInputSync = true;
    cropX.value = String(cropSourceRect.x);
    cropY.value = String(cropSourceRect.y);
    cropWidth.value = String(cropSourceRect.width);
    cropHeight.value = String(cropSourceRect.height);
    suppressCropInputSync = false;
  }

  function setCropSourceRect(nextRect, options = {}) {
    const updateInputs = options.updateInputs ?? true;
    const updateOverlay = options.updateOverlay ?? true;

    const videoWidth = sourceVideoWidth || player.videoWidth || 1;
    const videoHeight = sourceVideoHeight || player.videoHeight || 1;

    const width = clamp(Math.round(nextRect.width), 1, videoWidth);
    const height = clamp(Math.round(nextRect.height), 1, videoHeight);
    const x = clamp(Math.round(nextRect.x), 0, videoWidth - width);
    const y = clamp(Math.round(nextRect.y), 0, videoHeight - height);

    cropSourceRect.x = x;
    cropSourceRect.y = y;
    cropSourceRect.width = width;
    cropSourceRect.height = height;

    if (updateInputs) {
      updateCropInputsFromSource();
    }
    if (updateOverlay && isVideoReady()) {
      updateCropOverlay();
    }
  }

  function updateCropOverlay() {
    if (!isVideoReady()) {
      cropBox.classList.add('hidden');
      return;
    }

    const display = sourceToDisplay(cropSourceRect);
    cropBox.classList.remove('hidden');
    cropBox.style.left = `${display.x}px`;
    cropBox.style.top = `${display.y}px`;
    cropBox.style.width = `${display.width}px`;
    cropBox.style.height = `${display.height}px`;
  }

  function applyCropFromInputs() {
    if (suppressCropInputSync) {
      return;
    }

    const videoWidth = sourceVideoWidth || player.videoWidth || 1;
    const videoHeight = sourceVideoHeight || player.videoHeight || 1;

    const rawX = Number(cropX.value);
    const rawY = Number(cropY.value);
    const rawWidth = Number(cropWidth.value);
    const rawHeight = Number(cropHeight.value);

    let x = Number.isFinite(rawX) ? Math.round(rawX) : cropSourceRect.x;
    let y = Number.isFinite(rawY) ? Math.round(rawY) : cropSourceRect.y;
    let width = Number.isFinite(rawWidth) ? Math.round(rawWidth) : cropSourceRect.width;
    let height = Number.isFinite(rawHeight) ? Math.round(rawHeight) : cropSourceRect.height;

    x = clamp(x, 0, videoWidth - 1);
    y = clamp(y, 0, videoHeight - 1);
    width = clamp(width, 1, videoWidth);
    height = clamp(height, 1, videoHeight);

    if (x + width > videoWidth) {
      width = Math.max(1, videoWidth - x);
    }
    if (y + height > videoHeight) {
      height = Math.max(1, videoHeight - y);
    }

    setCropSourceRect({ x, y, width, height }, { updateInputs: true, updateOverlay: true });
  }

  function pointInRect(point, rect) {
    return point.x >= rect.x && point.x <= rect.x + rect.width && point.y >= rect.y && point.y <= rect.y + rect.height;
  }

  function getOverlayPoint(event) {
    const bounds = cropOverlay.getBoundingClientRect();
    const content = getContentBounds();
    return {
      x: clamp(event.clientX - bounds.left, content.left, content.right),
      y: clamp(event.clientY - bounds.top, content.top, content.bottom),
    };
  }

  function getResizeMode(point, rect) {
    const edge = 10;
    const nearLeft = Math.abs(point.x - rect.x) <= edge;
    const nearRight = Math.abs(point.x - (rect.x + rect.width)) <= edge;
    const nearTop = Math.abs(point.y - rect.y) <= edge;
    const nearBottom = Math.abs(point.y - (rect.y + rect.height)) <= edge;

    if (nearTop && nearLeft) return 'resize-nw';
    if (nearTop && nearRight) return 'resize-ne';
    if (nearBottom && nearLeft) return 'resize-sw';
    if (nearBottom && nearRight) return 'resize-se';
    if (nearTop) return 'resize-n';
    if (nearBottom) return 'resize-s';
    if (nearLeft) return 'resize-w';
    if (nearRight) return 'resize-e';
    return null;
  }

  function cursorForMode(mode) {
    switch (mode) {
      case 'resize-n':
      case 'resize-s':
        return 'ns-resize';
      case 'resize-e':
      case 'resize-w':
        return 'ew-resize';
      case 'resize-ne':
      case 'resize-sw':
        return 'nesw-resize';
      case 'resize-nw':
      case 'resize-se':
        return 'nwse-resize';
      case 'move':
        return 'move';
      default:
        return 'crosshair';
    }
  }

  function handleOverlayPointerDown(event) {
    if (!isVideoReady()) {
      return;
    }

    const point = getOverlayPoint(event);
    const displayRect = sourceToDisplay(cropSourceRect);
    const resizeMode = getResizeMode(point, displayRect);

    if (resizeMode) {
      pointerState = { mode: resizeMode, startPoint: point, startRect: displayRect };
    } else if (pointInRect(point, displayRect)) {
      pointerState = { mode: 'move', startPoint: point, startRect: displayRect };
    } else {
      pointerState = { mode: 'draw', startPoint: point };
    }

    cropOverlay.setPointerCapture(event.pointerId);
    cropOverlay.style.cursor = cursorForMode(pointerState.mode);
    event.preventDefault();
  }

  function handleOverlayPointerMove(event) {
    if (!pointerState || !isVideoReady()) {
      return;
    }

    const point = getOverlayPoint(event);
    const bounds = getContentBounds();

    if (pointerState.mode === 'draw') {
      const x1 = Math.min(pointerState.startPoint.x, point.x);
      const y1 = Math.min(pointerState.startPoint.y, point.y);
      const x2 = Math.max(pointerState.startPoint.x, point.x);
      const y2 = Math.max(pointerState.startPoint.y, point.y);
      const width = Math.max(4, x2 - x1);
      const height = Math.max(4, y2 - y1);
      const displayRect = {
        x: clamp(x1, bounds.left, bounds.right - width),
        y: clamp(y1, bounds.top, bounds.bottom - height),
        width,
        height,
      };
      setCropSourceRect(displayToSource(displayRect), { updateInputs: true, updateOverlay: true });
      return;
    }

    if (pointerState.mode.startsWith('resize-')) {
      const minSize = 4;
      const dx = point.x - pointerState.startPoint.x;
      const dy = point.y - pointerState.startPoint.y;
      const rect = {
        x: pointerState.startRect.x,
        y: pointerState.startRect.y,
        width: pointerState.startRect.width,
        height: pointerState.startRect.height,
      };

      if (pointerState.mode.includes('e')) {
        rect.width = Math.max(minSize, pointerState.startRect.width + dx);
      }
      if (pointerState.mode.includes('s')) {
        rect.height = Math.max(minSize, pointerState.startRect.height + dy);
      }
      if (pointerState.mode.includes('w')) {
        rect.x = pointerState.startRect.x + dx;
        rect.width = Math.max(minSize, pointerState.startRect.width - dx);
      }
      if (pointerState.mode.includes('n')) {
        rect.y = pointerState.startRect.y + dy;
        rect.height = Math.max(minSize, pointerState.startRect.height - dy);
      }

      rect.x = clamp(rect.x, bounds.left, bounds.right - minSize);
      rect.y = clamp(rect.y, bounds.top, bounds.bottom - minSize);
      rect.width = clamp(rect.width, minSize, bounds.right - rect.x);
      rect.height = clamp(rect.height, minSize, bounds.bottom - rect.y);

      setCropSourceRect(displayToSource(rect), { updateInputs: true, updateOverlay: true });
      return;
    }

    const dx = point.x - pointerState.startPoint.x;
    const dy = point.y - pointerState.startPoint.y;
    const moved = {
      x: pointerState.startRect.x + dx,
      y: pointerState.startRect.y + dy,
      width: pointerState.startRect.width,
      height: pointerState.startRect.height,
    };
    moved.x = clamp(moved.x, bounds.left, bounds.right - moved.width);
    moved.y = clamp(moved.y, bounds.top, bounds.bottom - moved.height);
    setCropSourceRect(displayToSource(moved), { updateInputs: true, updateOverlay: true });
  }

  function handleOverlayPointerUp(event) {
    if (!pointerState) {
      return;
    }
    pointerState = null;
    if (cropOverlay.hasPointerCapture(event.pointerId)) {
      cropOverlay.releasePointerCapture(event.pointerId);
    }
    cropOverlay.style.cursor = 'crosshair';
  }

  function handleOverlayHover(event) {
    if (!isVideoReady() || pointerState) {
      return;
    }
    const point = getOverlayPoint(event);
    const displayRect = sourceToDisplay(cropSourceRect);
    const mode = getResizeMode(point, displayRect) || (pointInRect(point, displayRect) ? 'move' : 'draw');
    cropOverlay.style.cursor = cursorForMode(mode);
  }

  function syncPlaybackUi() {
    const duration = Number.isFinite(player.duration) ? player.duration : 0;
    if (!Number.isFinite(Number(videoScrub.max)) || Number(videoScrub.max) !== duration) {
      videoScrub.max = String(duration);
    }
    if (!videoScrub.matches(':active')) {
      videoScrub.value = String(player.currentTime || 0);
    }
    videoTime.textContent = `${(player.currentTime || 0).toFixed(2)} / ${duration.toFixed(2)}`;
    playToggleBtn.textContent = player.paused ? 'Play' : 'Pause';
  }

  function init() {
    cropOverlay.addEventListener('pointerdown', handleOverlayPointerDown);
    cropOverlay.addEventListener('pointermove', handleOverlayPointerMove);
    cropOverlay.addEventListener('pointerup', handleOverlayPointerUp);
    cropOverlay.addEventListener('pointercancel', handleOverlayPointerUp);
    cropOverlay.addEventListener('pointerleave', () => {
      if (!pointerState) {
        cropOverlay.style.cursor = 'crosshair';
      }
    });
    cropOverlay.addEventListener('mousemove', handleOverlayHover);

    for (const cropInput of [cropX, cropY, cropWidth, cropHeight]) {
      cropInput.addEventListener('input', applyCropFromInputs);
      cropInput.addEventListener('change', applyCropFromInputs);
    }

    player.addEventListener('loadedmetadata', () => {
      sourceVideoWidth = player.videoWidth || sourceVideoWidth;
      sourceVideoHeight = player.videoHeight || sourceVideoHeight;
      syncPlaybackUi();
      updateCropOverlay();
    });
    player.addEventListener('play', syncPlaybackUi);
    player.addEventListener('pause', syncPlaybackUi);
    window.addEventListener('resize', updateCropOverlay);

    cropBox.classList.add('hidden');
    syncPlaybackUi();
  }

  function setSourceDimensions(width, height) {
    sourceVideoWidth = width;
    sourceVideoHeight = height;
  }

  function setCropToFullFrame(width, height) {
    setCropSourceRect({ x: 0, y: 0, width, height }, { updateInputs: true, updateOverlay: true });
  }

  async function togglePlay() {
    if (player.paused) {
      await player.play();
    } else {
      player.pause();
    }
    syncPlaybackUi();
  }

  function scrubTo(value) {
    player.currentTime = Number(value);
    syncPlaybackUi();
  }

  function getCropRect() {
    return {
      x: cropSourceRect.x,
      y: cropSourceRect.y,
      width: cropSourceRect.width,
      height: cropSourceRect.height,
    };
  }

  return {
    init,
    syncPlaybackUi,
    setSourceDimensions,
    setCropToFullFrame,
    togglePlay,
    scrubTo,
    getCropRect,
  };
}
