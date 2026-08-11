/* 知识图谱：自研力导向布局 + SVG 渲染（零依赖、离线可用）。
 * 数据来自 /api/graph；点击节点跳转对应页面。 */
(() => {
  const container = document.getElementById('graph-container');
  if (!container) return;

  const W = 1200, H = 760;
  const COLORS = {
    knowledge: '#4f8ef7',
    category: '#9aa5b1',
    question: '#f7a83e',
    mistake: '#e5534b',
  };
  const RADIUS = { knowledge: 15, category: 8, question: 11, mistake: 11 };
  const EDGE_COLORS = {
    related: '#cbd5e1',
    belongs_to: '#dbe4f0',
    tested_by: '#f7a83e',
  };

  function linkFor(node) {
    if (node.kind === 'question') return `/questions/${node.id.slice(2)}`;
    if (node.kind === 'mistake') return `/mistakes/${node.id.slice(2)}`;
    if (node.kind === 'category') return `/knowledge?category=${encodeURIComponent(node.category || node.label)}`;
    return `/knowledge/${encodeURIComponent(node.id)}`;
  }

  async function render() {
    const resp = await fetch('/api/graph');
    const data = await resp.json();
    const nodes = data.nodes.map((n) => ({ ...n, x: W / 2 + (Math.random() - 0.5) * W, y: H / 2 + (Math.random() - 0.5) * H, vx: 0, vy: 0 }));
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const edges = data.edges.filter((e) => byId.has(e.source) && byId.has(e.target));

    // ---- 力导向模拟（斥力 + 弹簧 + 重力 + 阻尼） ----
    const ITER = 350, REPULSION = 2600, ATTRACTION = 0.04, GRAVITY = 0.015, DAMPING = 0.82;
    for (let iter = 0; iter < ITER; iter++) {
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const a = nodes[i], b = nodes[j];
          let dx = a.x - b.x, dy = a.y - b.y;
          let d2 = dx * dx + dy * dy;
          if (d2 < 4) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = 4; }
          const d = Math.sqrt(d2);
          const f = REPULSION / d2;
          a.vx += (dx / d) * f; a.vy += (dy / d) * f;
          b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
        }
      }
      for (const e of edges) {
        const a = byId.get(e.source), b = byId.get(e.target);
        const dx = b.x - a.x, dy = b.y - a.y;
        const d = Math.sqrt(dx * dx + dy * dy) || 1;
        const f = ATTRACTION * (d - 130);
        a.vx += (dx / d) * f; a.vy += (dy / d) * f;
        b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
      }
      for (const n of nodes) {
        n.vx += (W / 2 - n.x) * GRAVITY;
        n.vy += (H / 2 - n.y) * GRAVITY;
        n.vx *= DAMPING; n.vy *= DAMPING;
        n.x += n.vx; n.y += n.vy;
      }
    }

    // ---- 渲染 SVG ----
    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);

    const edgeLayer = document.createElementNS(NS, 'g');
    for (const e of edges) {
      const a = byId.get(e.source), b = byId.get(e.target);
      const line = document.createElementNS(NS, 'line');
      line.setAttribute('x1', a.x); line.setAttribute('y1', a.y);
      line.setAttribute('x2', b.x); line.setAttribute('y2', b.y);
      line.setAttribute('stroke', EDGE_COLORS[e.type] || '#cbd5e1');
      line.setAttribute('stroke-width', e.type === 'tested_by' ? 1.6 : 1);
      line.setAttribute('opacity', 0.7);
      line.setAttribute('title', e.type);
      edgeLayer.appendChild(line);
    }
    svg.appendChild(edgeLayer);

    const nodeLayer = document.createElementNS(NS, 'g');
    for (const n of nodes) {
      const g = document.createElementNS(NS, 'g');
      g.setAttribute('transform', `translate(${n.x},${n.y})`);
      g.style.cursor = 'pointer';
      g.addEventListener('click', () => { window.location.href = linkFor(n); });

      const circle = document.createElementNS(NS, 'circle');
      circle.setAttribute('r', RADIUS[n.kind] || 10);
      circle.setAttribute('fill', COLORS[n.kind] || '#94a3b8');
      circle.setAttribute('stroke', '#fff');
      circle.setAttribute('stroke-width', 1.5);
      g.appendChild(circle);

      if (n.kind !== 'category' || n.level <= 2) {
        const label = document.createElementNS(NS, 'text');
        label.setAttribute('x', RADIUS[n.kind] + 4);
        label.setAttribute('y', 4);
        label.setAttribute('font-size', 11);
        label.setAttribute('fill', '#334155');
        label.textContent = n.label || n.id;
        g.appendChild(label);
      }
      const title = document.createElementNS(NS, 'title');
      title.textContent = `${n.label || n.id}（${n.kind}）`;
      g.appendChild(title);
      nodeLayer.appendChild(g);
    }
    svg.appendChild(nodeLayer);
    container.appendChild(svg);
  }

  render().catch((err) => {
    container.innerHTML = `<p class="error">图谱加载失败：${err.message}</p>`;
  });
})();
