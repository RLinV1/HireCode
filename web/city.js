'use strict';

// The buildings stay on the lower canvas. Only the signal paths need repainting.
(() => {
  const board = document.querySelector('#city-board');
  const signals = document.querySelector('#city-signals');
  const pen = board.getContext('2d');
  const light = signals.getContext('2d');
  const root = document.documentElement;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  let frame;
  let visible = false;
  let paths = [];
  let palette;
  let width, height, scale;

  function draw(points, fill, stroke, lineWidth = 1) {
    pen.beginPath();
    for (const [x, y] of points) pen.lineTo(x, y);
    if (fill) {
      pen.closePath();
      pen.fillStyle = fill;
      pen.fill();
    }
    if (stroke) {
      pen.strokeStyle = stroke;
      pen.lineWidth = lineWidth;
      pen.stroke();
    }
  }

  // A roof is a diamond with a 2:1 projection. Its front corner faces the viewer.
  function block(x, y, size, depth, faces, windows = false) {
    const left = [x - size, y];
    const front = [x, y + size / 2];
    const right = [x + size, y];
    const bottom = [x, front[1] + depth];
    draw([left, front, bottom, [left[0], y + depth]], faces[0], palette.edge);
    draw([front, right, [right[0], y + depth], bottom], faces[1], palette.edge);
    draw([left, [x, y - size / 2], right, front], faces[2], palette.edge);
    if (!windows) return;
    for (const side of [-1, 1]) {
      for (let floor = 6; floor < depth - 2; floor += 7) {
        draw([[x + side * 2, front[1] + floor - 1],
          [x + side * (size - 2), y + floor + 1]], null, palette.floor, 1.5);
      }
      for (let i = 7; i < size - 3; i += 7) {
        const top = front[1] - i / 2;
        draw([[x + side * i, top], [x + side * i, top + depth]], null, palette.edge, .55);
      }
    }
  }

  function tower(x, y, size, tall, seed, active) {
    const faces = active ? palette.indigo : palette.city[seed % palette.city.length];
    block(x, y - tall, size, tall, faces, true);
    if (seed % 4 === 2 || active) {
      block(x, y - tall - 9, size * .67, 9, faces);
      block(x, y - tall - 14, size * .4, 5, faces);
      if (active) {
        draw([[x, y - tall - 14], [x, y - tall - 37]], null, palette.beacon, 1.6);
        pen.fillStyle = palette.beacon;
        pen.beginPath();
        pen.arc(x, y - tall - 38, 3, 0, 2 * Math.PI);
        pen.fill();
      }
    } else if (seed % 4 === 1) {
      block(x - 4, y - tall - 5, size * .36, 5, faces);
    }
  }

  function processor() {
    block(0, 0, 119, 10, palette.city[1]);
    block(0, -12, 107, 13, palette.indigo);
    block(0, -21, 93, 10, palette.indigo);
    draw([[-84, -21], [0, -63], [84, -21], [0, 21], [-84, -21]], null, '#aaaaff');
    pen.lineCap = 'round';
    pen.lineJoin = 'round';
    draw([[-19, -33], [-40, -22], [-19, -11]], null, '#fff', 5);
    draw([[19, -33], [40, -22], [19, -11]], null, '#fff', 5);
    draw([[9, -39], [-9, -5]], null, '#d5d6ff', 5);
  }

  function render() {
    const ratio = Math.min(2, devicePixelRatio);
    const mobile = board.clientWidth < 700;
    scale = mobile ? Math.min(.8, board.clientWidth / 570) : Math.min(1.4, board.clientWidth / 1330, board.clientHeight / 360);
    width = board.clientWidth / scale;
    height = board.clientHeight / scale;
    if (!width || !height) return;
    for (const ctx of [pen, light]) {
      ctx.canvas.width = Math.round(board.clientWidth * ratio);
      ctx.canvas.height = Math.round(board.clientHeight * ratio);
      ctx.setTransform(ratio * scale, 0, 0, ratio * scale, ctx.canvas.width / 2, ctx.canvas.height * .69);
    }
    const day = root.dataset.theme === 'light';
    palette = day ? {
      city: [['#dce1ed', '#eff1f8', '#fff'], ['#cfd6ea', '#e6eafa', '#f8faff'], ['#e1e5ed', '#f3f4f8', '#fff']],
      edge: '#8795b183', floor: '#8795b147', grid: '#dbe0eb', beacon: '#4f46e5', wire: '#8a8ae6',
      indigo: ['#3730a3', '#4f46e5', '#6761f2']
    } : {
      city: [['#191e36', '#2a314f', '#3b4365'], ['#1b203b', '#30375b', '#484f73'], ['#141929', '#242b44', '#363f5b']],
      edge: '#8f9cce55', floor: '#95a1d13d', grid: '#262d4a', beacon: '#babdff', wire: '#726ae3',
      indigo: ['#342d9e', '#514ae0', '#7068f6']
    };
    const half = width / 2;
    const bottom = height * .31;
    pen.lineJoin = 'round';
    for (let i = -Math.ceil(half / 46); i <= Math.ceil(half / 46); i++) {
      for (const sign of [-1, 1]) {
        draw([[i * 92 - sign * 280, -140], [i * 92 + sign * bottom * 2, bottom]], null, palette.grid, .9);
      }
    }
    // Fade the distant end of the drafting grid into the page.
    const fade = pen.createLinearGradient(0, -140, 0, 0);
    fade.addColorStop(0, 'rgba(0,0,0,1)');
    fade.addColorStop(1, 'rgba(0,0,0,0)');
    pen.globalCompositeOperation = 'destination-out';
    pen.fillStyle = fade;
    pen.fillRect(-half, -140, width, 140);
    pen.globalCompositeOperation = 'source-over';
    paths = [];
    for (const side of [-1, 1]) {
      for (let i = 0; i < 6; i++) {
        const start = 22 + i * 15;
        const y = (119 - start) / 2 + 10;
        const run = mobile ? 36 : 92;
        const rise = mobile ? 74 : 150;
        const corner = start + run;
        const route = [
          [start, y], [corner, y + run / 2],
          [corner + rise, y + (run - rise) / 2],
          [corner + rise + run, y + run - rise / 2]
        ];
        paths.push(route.map(([x, y]) => [side * x, y]));
      }
    }
    for (const path of paths) {
      draw(path, null, palette.wire, 1.4);
      pen.fillStyle = palette.wire;
      pen.beginPath();
      pen.arc(...path.at(-1), 3.2, 0, Math.PI * 2);
      pen.fill();
    }
    for (let row = 0; row < 6; row++) {
      for (const side of [-1, 1]) {
        const offset = (row % 2) * 42;
        for (let column = 0; column < half / 84 + 1; column++) {
          const x = column * 84 + offset;
          const seed = (column * 47 + row * 79 + (side === 1 ? 53 : 17)) % 101;
          const y = row * 42 - 96;
          const close = mobile ? 180 : 305;
          if (x < close + row * (mobile ? 9 : 29) || seed % 11 === 0) continue;
          const active = row === 1 && column === (mobile ? 2 : side === -1 ? 5 : 4);
          const limit = Math.min(1, (x - close + 90) / (mobile ? 150 : 255));
          const desiredHeight = active ? (mobile ? 98 : 136) : (30 + seed * 1.14) * limit;
          const tall = Math.min(desiredHeight, height * .69 + y - 43);
          pen.globalAlpha = row === 0 ? .52 : 1;
          tower(side * x, y, 34 + seed % 7, tall, seed, active);
        }
      }
    }
    pen.globalAlpha = 1;
    processor();
    animate();
  }

  function animate() {
    cancelAnimationFrame(frame);
    light.clearRect(-width / 2, -height, width, height * 2);
    if (!visible || reduce.matches) return;
    const start = performance.now();
    function tick(now) {
      const elapsed = now - start;
      light.clearRect(-width / 2, -height, width, height * 2);
      if (elapsed > 4600) return;
      light.lineCap = 'round';
      light.lineWidth = 2.7;
      light.strokeStyle = palette.beacon;
      light.shadowColor = '#7971ff';
      light.shadowBlur = 8;
      light.setLineDash([28, 800]);
      paths.forEach((path, i) => {
        const distance = (elapsed - (i % 6) * 230 - (i > 5 ? 160 : 0)) * .19;
        if (distance < 0) return;
        light.lineDashOffset = -distance;
        light.beginPath();
        for (const point of path) light.lineTo(...point);
        light.stroke();
      });
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }
  const hero = document.querySelector('.hero');
  new ResizeObserver(render).observe(board);
  new MutationObserver(render).observe(root, {attributes: true, attributeFilter: ['data-theme']});
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    animate();
  }).observe(board);
  reduce.addEventListener('change', animate);
  hero.addEventListener('pointerenter', animate);
  render();
})();
