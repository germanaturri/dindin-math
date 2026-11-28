/* Gráficos em SVG puro (sem bibliotecas externas: funciona offline e é leve).
   Cada função recebe o elemento onde desenhar e os dados já calculados pela API. */
const Graficos = {
  /* Rosca (donut) com o total no centro: itens = [{nome, total, cor, percentual}] */
  rosca(el, itens, { rotuloCentro = 'Total' } = {}) {
    const total = itens.reduce((s, i) => s + i.total, 0);
    if (!total) { el.innerHTML = '<p class="vazio">Sem dados neste período.</p>'; return; }
    const R = 80, r = 52, cx = 100, cy = 100; let ang = -Math.PI / 2;
    const fatias = itens.map((i) => {
      const a = (i.total / total) * Math.PI * 2, a2 = ang + a, grande = a > Math.PI ? 1 : 0;
      const p = (rad, raio) => [cx + raio * Math.cos(rad), cy + raio * Math.sin(rad)];
      const [x1, y1] = p(ang, R), [x2, y2] = p(a2 - 0.0001, R), [x3, y3] = p(a2 - 0.0001, r), [x4, y4] = p(ang, r);
      const d = `M${x1},${y1} A${R},${R} 0 ${grande} 1 ${x2},${y2} L${x3},${y3} A${r},${r} 0 ${grande} 0 ${x4},${y4} Z`;
      ang = a2;
      return `<path d="${d}" fill="${i.cor}" stroke="#fff" stroke-width="2"><title>${esc(i.nome)}: ${fmt.moeda(i.total)} (${i.percentual}%)</title></path>`;
    }).join('');
    el.innerHTML = `<div style="display:flex;flex-wrap:wrap;gap:18px;align-items:center;justify-content:center">
      <svg viewBox="0 0 200 200" role="img" aria-label="Gráfico de rosca" style="width:190px;flex:none">${fatias}
        <text x="100" y="94" text-anchor="middle" font-size="12" fill="#6B7280">${rotuloCentro}</text>
        <text x="100" y="114" text-anchor="middle" font-size="16" font-weight="800" fill="#111827">${fmt.moeda(total)}</text></svg>
      <div class="legenda" style="flex:1;min-width:210px">${itens.slice(0, 8).map((i) => `<div><span class="bola" style="background:${i.cor}"></span>${esc(i.nome)}<span style="color:#6B7280;font-size:12px">${i.percentual}%</span><span class="v num">${fmt.moeda(i.total)}</span></div>`).join('')}</div></div>`;
  },

  /* Barras agrupadas: entradas x saídas por mês. dados = [{mes, entradas, saidas}] */
  barras(el, dados) {
    while (dados.length > 1 && !dados[0].entradas && !dados[0].saidas) dados = dados.slice(1); // ignora meses vazios no início
    const curto = dados.length > 7;
    const W = 560, H = 240, mE = 54, mB = 28, mT = 12, larg = W - mE - 10, alt = H - mB - mT;
    const max = Math.max(1, ...dados.flatMap((d) => [d.entradas, d.saidas]));
    const passo = Math.pow(10, Math.floor(Math.log10(max))); const topo = Math.ceil(max / passo) * passo;
    const grupo = larg / dados.length, b = Math.min(26, grupo / 3);
    const y = (v) => mT + alt - (v / topo) * alt;
    let svg = '';
    for (let k = 0; k <= 4; k++) { const v = (topo / 4) * k, yy = y(v);
      svg += `<line x1="${mE}" x2="${W - 10}" y1="${yy}" y2="${yy}" stroke="#EEF0F2"/><text x="${mE - 8}" y="${yy + 4}" text-anchor="end" font-size="10.5" fill="#6B7280">${v >= 1000 ? (v / 1000).toLocaleString('pt-BR') + ' mil' : v.toLocaleString('pt-BR')}</text>`; }
    dados.forEach((d, i) => {
      const x0 = mE + i * grupo + grupo / 2;
      svg += `<rect x="${x0 - b - 2}" y="${y(d.entradas)}" width="${b}" height="${mT + alt - y(d.entradas)}" rx="4" fill="#10B981"><title>Entradas ${fmt.mes(d.mes)}: ${fmt.moeda(d.entradas)}</title></rect>`;
      svg += `<rect x="${x0 + 2}" y="${y(d.saidas)}" width="${b}" height="${mT + alt - y(d.saidas)}" rx="4" fill="#F87171"><title>Saídas ${fmt.mes(d.mes)}: ${fmt.moeda(d.saidas)}</title></rect>`;
      svg += `<text x="${x0}" y="${H - 8}" text-anchor="middle" font-size="${curto ? 10 : 11}" fill="#374151">${curto ? fmt.mes(d.mes).replace(/\/20(\d\d)$/, '/$1') : fmt.mes(d.mes)}</text>`;
    });
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Entradas e saídas por mês">${svg}</svg>
      <div style="display:flex;gap:16px;font-size:13px;margin-top:6px"><span><span class="bola" style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#10B981"></span> Entradas</span><span><span style="display:inline-block;width:10px;height:10px;border-radius:3px;background:#F87171"></span> Saídas</span></div>`;
  },

  /* Barras horizontais simples: itens = [{nome, total, percentual}] */
  horizontais(el, itens, cor = '#047857') {
    if (!itens.length) { el.innerHTML = '<p class="vazio">Sem dados neste período.</p>'; return; }
    const max = Math.max(...itens.map((i) => i.total));
    el.innerHTML = itens.map((i) => `<div style="margin-bottom:12px"><div style="display:flex;justify-content:space-between;font-size:13.5px;margin-bottom:5px"><span>${esc(i.nome)}</span><b class="num" style="color:var(--tinta)">${fmt.moeda(i.total)} <span style="color:var(--suave);font-weight:500">· ${i.percentual}%</span></b></div>
      <div class="barra" style="height:10px"><i style="width:${(i.total / max) * 100}%;background:${i.cor || cor}"></i></div></div>`).join('');
  },
};
