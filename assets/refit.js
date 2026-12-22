(() => {
  'use strict';
  const root = document.getElementById('bolton-refit');
  if (!root || !window.CSS?.supports('clip-path', 'inset(0)')) return;

  const find = selector => root.querySelector(selector);
  const all = selector => [...root.querySelectorAll(selector)];
  const stage = find('.aer-stage');
  const fitted = find('.aer-fitted');
  const original = find('.aer-original img');
  const selector = find('.aer-switch');
  const modes = all('.aer-switch button');
  const views = [find('.aer-sketch'), find('.aer-compare')];
  const bars = all('.aer-tools');
  const ranges = [find('.aer-progress input'), find('.aer-compare input')];
  const play = find('.aer-play');
  const hint = find('#aer-hint');
  const wash = find('#aer-wash');
  const paper = find('#aer-paper');
  const notes = find('#aer-notations');
  const before = find('.aer-before');
  const after = find('.aer-after');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const positions = [51, 47];
  const played = [false, false];
  const clamp = n => Math.min(1, Math.max(0, n));
  const ease = n => n * n * (3 - 2 * n);
  const mix = (from, to, t) => from + (to - from) * ease(clamp(t));
  let mode = 0;
  let frame = 0;
  let animation = null;
  let introPending = !reduced.matches;
  let observer;
  let strokes;
  let traceProgress = 1;

  // Each group starts drawing a little later than the previous one.
  function trace(progress) {
    if (progress === traceProgress) return;
    traceProgress = progress;
    if (!strokes) {
      const groups = all('.aer-trace');
      strokes = all('.aer-trace path, .aer-trace ellipse').map((path, i) => {
        path.setAttribute('pathLength', '1');
        path.style.strokeDasharray = '1 1';
        const start = (i % 7) * .043 + groups.indexOf(path.closest('.aer-trace')) * .048;
        return { path, start };
      });
    }
    for (const { path, start } of strokes) {
      path.style.strokeDashoffset = 1 - ease(clamp((progress - start) / .44));
    }
    notes.style.opacity = clamp((progress - .69) / .28);
  }

  function render(value) {
    positions[mode] = value;
    const percent = Math.round(value);
    const input = ranges[mode];
    input.value = String(percent);
    input.setAttribute('aria-valuetext', mode
      ? percent + '% before, ' + (100 - percent) + '% after'
      : percent + '% photograph');
    for (const button of bars[mode].querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(Number(button.dataset.value) === percent));
    }
    if (mode === 0) {
      // The wipe follows the diagonal in the drawing's 1120 x 1080 viewBox.
      wash.setAttribute('gradientTransform', 'translate(' + (1340 - 15.6 * value) + ' 805)');
      paper.style.visibility = value >= 100 ? 'hidden' : 'visible';
    } else {
      stage.style.setProperty('--split', value + '%');
      before.hidden = value < 32;
      after.hidden = value > 71;
    }
  }

  function label() {
    const subject = mode ? 'comparison' : 'reveal';
    play.querySelector('span').textContent = frame ? 'Pause' : animation ? 'Resume'
      : (played[mode] ? 'Replay ' : 'Play ') + subject;
    play.querySelector('path').setAttribute('d', frame
      ? 'M5 4h5v16H5zM14 4h5v16h-5z' : 'M6 4l13 8-13 8z');
  }

  function stop() {
    introPending = false;
    observer?.disconnect();
    cancelAnimationFrame(frame);
    frame = 0;
    animation = null;
    trace(1);
    label();
  }

  // An entry animation stops at a split sketch so the effect stays visible.
  // An explicit play goes all the way to the photo. Manual controls take priority.
  function animate(duration, draw, elapsed = 0) {
    const start = performance.now() - elapsed;
    function tick(now) {
      const fraction = clamp((now - start) / duration);
      draw(fraction);
      if (fraction < 1) {
        frame = requestAnimationFrame(tick);
      } else {
        frame = 0;
        animation = null;
        label();
      }
    }
    animation = { duration, draw, start };
    frame = requestAnimationFrame(tick);
    label();
  }

  function togglePlayback() {
    if (!animation) {
      playThrough();
    } else if (frame) {
      animation.elapsed = performance.now() - animation.start;
      cancelAnimationFrame(frame);
      frame = 0;
      label();
    } else {
      animate(animation.duration, animation.draw, animation.elapsed);
    }
  }

  function playThrough(intro = false) {
    stop();
    if (!intro) played[mode] = true;
    const start = positions[mode];
    if (mode === 1) {
      animate(reduced.matches ? 2200 : 4400, t => {
        render(t < .32 ? mix(start, 100, t / .29)
          : t < .8 ? mix(100, 0, (t - .36) / .4)
          : mix(0, 47, (t - .81) / .19));
      });
    } else {
      const finish = intro ? 51 : 100;
      const duration = reduced.matches ? 1900 : intro ? 2900 : 4500;
      let traced = reduced.matches;
      animate(duration, t => {
        if (!intro && t < .1) {
          render(mix(start, 0, t / .1));
          return;
        }
        if (!traced) {
          const progress = clamp((t - (intro ? 0 : .1)) / .32);
          trace(.16 + .84 * progress);
          traced = progress === 1;
        }
        const begin = reduced.matches ? .15 : intro ? .29 : .4;
        render(mix(0, finish, (t - begin) / (1 - begin)));
      });
    }
  }

  function select(index) {
    stop();
    mode = index;
    modes.forEach((button, i) => {
      button.setAttribute('aria-pressed', String(i === mode));
      views[i].hidden = bars[i].hidden = i !== mode;
    });
    hint.textContent = mode ? 'Drag the handle to compare' : 'Slide from sketch to photo';
    render(positions[mode]);
    label();
  }

  modes.forEach((button, i) => button.addEventListener('click', () => select(i)));
  play.addEventListener('click', togglePlayback);
  ranges.forEach(input => {
    input.addEventListener('pointerdown', stop);
    input.addEventListener('keydown', stop);
    input.addEventListener('input', () => {
      stop();
      render(input.valueAsNumber);
    });
  });
  for (const button of all('[data-value]')) {
    button.addEventListener('click', () => {
      stop();
      render(Number(button.dataset.value));
    });
  }

  // Lay out controls before lazy image loading finishes. Do not offer a
  // comparison until both photographs have loaded successfully.
  const controls = all('button, input');
  controls.forEach(control => { control.disabled = true; });
  views[0].hidden = bars[0].hidden = selector.hidden = find('.aer-actions').hidden = false;
  render(positions[0]);

  function comparisonReady() {
    if (original.naturalWidth) modes[1].disabled = false;
    else selector.hidden = true;
  }
  function ready() {
    if (!fitted.naturalWidth) {
      selector.hidden = bars[0].hidden = find('.aer-actions').hidden = true;
      return;
    }
    controls.forEach(control => { control.disabled = control === modes[1]; });
    if (original.complete) comparisonReady();
    else {
      original.addEventListener('load', comparisonReady, { once: true });
      original.addEventListener('error', comparisonReady, { once: true });
      original.loading = 'eager';
    }
    if (introPending && 'IntersectionObserver' in window) {
      observer = new IntersectionObserver(entries => {
        if (introPending && entries.some(entry => entry.intersectionRatio >= .4)) playThrough(true);
      }, { threshold: .4 });
      observer.observe(stage);
    }
  }
  reduced.addEventListener?.('change', () => {
    if (reduced.matches) stop();
  });
  if (fitted.complete) ready();
  else {
    fitted.addEventListener('load', ready, { once: true });
    fitted.addEventListener('error', ready, { once: true });
  }
})();
