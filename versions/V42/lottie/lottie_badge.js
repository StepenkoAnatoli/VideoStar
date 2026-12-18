// V40 scene: a Lottie animation played on V40's virtual clock.
//
// Contract (V40 ARCHITECTURE.md, "The scene contract"): default export {setup(ctx) -> {render(t, frame)}}.
// lottie-web never plays here. Each frame seeks the animation to the shot time with
// goToAndStop, so frame N is the same picture on every run and lottie's own timers never run.
//
// params:
//   animation   URL of the Lottie JSON (default /lottie-assets/check-badge.json)
//   player      URL of lottie-web's SVG player (default /lottie/lottie_svg.min.js)
//   size        badge size as a fraction of the frame width (default 0.4)
//   top         badge top as a fraction of the frame height (default 0.3)
//   caption     text under the badge, reported to V40's overlay checks as data-vs-text
//   offset      seconds into the animation at shot time 0 (default 0)

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = src;
    s.onload = resolve;
    s.onerror = () => reject(new Error(`could not load ${src}`));
    document.head.appendChild(s);
  });
}

export default {
  async setup(ctx) {
    const p = ctx.params;
    await loadScript(p.player || '/lottie/lottie_svg.min.js');
    const res = await fetch(p.animation || '/lottie-assets/check-badge.json');
    if (!res.ok) throw new Error(`animation not found: ${res.status}`);
    const data = await res.json();

    document.body.style.background = p.background || '#0b1220';
    const size = Math.round(ctx.width * (p.size ?? 0.4));
    const box = document.createElement('div');
    Object.assign(box.style, {
      position: 'absolute', width: `${size}px`, height: `${size}px`,
      left: `${Math.round((ctx.width - size) / 2)}px`, top: `${Math.round(ctx.height * (p.top ?? 0.3))}px`,
    });
    ctx.overlay.appendChild(box);

    const anim = window.lottie.loadAnimation({
      container: box, renderer: 'svg', loop: false, autoplay: false, animationData: data,
      rendererSettings: { preserveAspectRatio: 'xMidYMid meet', progressiveLoad: false },
    });
    if (!anim.isLoaded) await new Promise(r => anim.addEventListener('DOMLoaded', r));

    if (p.caption) {
      const cap = document.createElement('div');
      cap.dataset.vsText = 'caption';
      cap.textContent = p.caption;
      Object.assign(cap.style, {
        position: 'absolute', left: '10%', width: '80%', textAlign: 'center', color: '#fff',
        top: `${Math.round(ctx.height * (p.top ?? 0.3)) + size + Math.round(ctx.height * 0.03)}px`,
        font: `700 ${Math.round(ctx.height * 0.04)}px "DejaVu Sans", sans-serif`,
      });
      ctx.overlay.appendChild(cap);
    }

    const last = data.op - data.ip - 1;           // the last frame lottie can show
    return {
      render(t) {
        const f = Math.max(0, Math.min(last, ((p.offset || 0) + t) * data.fr));
        anim.goToAndStop(f, true);
        return { lottie: { name: data.nm, frame: +f.toFixed(3), last } };
      },
    };
  },
};
