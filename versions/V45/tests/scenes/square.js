// A white square that crosses the frame: where it is says which frame this is.
export default { setup(ctx) {
  const d = document.createElement('div');
  Object.assign(d.style, { position: 'absolute', width: '10%', height: '100%', top: '0', background: '#fff' });
  ctx.stage.appendChild(d);
  return { render(t) { d.style.left = `${t * 40}%`; return { camera: null, bodies: {}, events: [] }; } };
} };
