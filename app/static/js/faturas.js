/* Faturas do cartão: lista por cartão + detalhe com as compras + pagar/reabrir */
let faturaSel = null;
const NOME_STATUS = { ABERTA: 'Aberta', FECHADA: 'Fechada', PAGA: 'Paga' };

window.aoCarregarCartoes = (lista) => {
  const sel = $('#selCartao'), atual = sel.value;
  sel.innerHTML = lista.map((c) => `<option value="${c.id}">${esc(c.nome)}</option>`).join('');
  $('#areaFaturas').hidden = !lista.length;
  if (atual && lista.some((c) => c.id == atual)) sel.value = atual;
  if (lista.length) carregarFaturas();
};

async function carregarFaturas() {
  const faturas = await API.get(`/api/cartoes/${$('#selCartao').value}/faturas`);
  const mesHoje = mesAtual();
  // por padrão abre a primeira fatura não paga mais próxima; senão a mais recente
  if (!faturaSel || !faturas.some((f) => f.id === faturaSel)) {
    const pendentes = faturas.filter((f) => f.status !== 'PAGA').sort((a, b) => a.mes_referencia.localeCompare(b.mes_referencia));
    faturaSel = (pendentes[0] || faturas[0])?.id || null;
  }
  $('#listaFaturas').innerHTML = faturas.length ? `<table class="tabela"><tbody>${faturas.map((f) => `
    <tr data-fatura="${f.id}" style="cursor:pointer;${f.id === faturaSel ? 'background:var(--verde-claro)' : ''}">
      <td style="white-space:nowrap"><b style="color:var(--tinta)">${fmt.mes(f.mes_referencia)}</b>${f.mes_referencia === mesHoje ? ' <small style="color:var(--verde)">• mês atual</small>' : ''}<br><small style="color:var(--suave)">vence ${fmt.data(f.data_vencimento)}</small></td>
      <td><span class="etiqueta st-${f.status}">${NOME_STATUS[f.status]}</span></td>
      <td class="dir num"><b>${fmt.moeda(f.total)}</b></td></tr>`).join('')}</tbody></table>`
    : '<p class="vazio">Nenhuma compra no crédito neste cartão.</p>';
  if (faturaSel) mostrarFatura(faturaSel); else $('#detalheFatura').innerHTML = '<p class="vazio">Sem faturas.</p>';
}

async function mostrarFatura(id) {
  faturaSel = id;
  $$('#listaFaturas tr').forEach((tr) => (tr.style.background = tr.dataset.fatura == id ? 'var(--verde-claro)' : ''));
  const f = await API.get('/api/faturas/' + id);
  $('#detalheFatura').innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:start;gap:12px;flex-wrap:wrap">
      <div><h3 style="margin:0 0 4px">Fatura de ${fmt.mesLongo(f.mes_referencia)} · ${esc(f.cartao)}</h3>
        <small style="color:var(--suave)">Fecha em ${fmt.data(f.data_fechamento)} · vence em ${fmt.data(f.data_vencimento)}${f.data_pagamento ? ' · paga em ' + fmt.data(f.data_pagamento) : ''}</small></div>
      <div style="display:flex;gap:8px;align-items:center"><span class="etiqueta st-${f.status}">${NOME_STATUS[f.status]}</span>
        ${f.status === 'PAGA' ? '<button class="btn sec peq" id="reabrir">Desfazer pagamento</button>' : (f.qtd_lancamentos ? '<button class="btn peq" id="pagar">Marcar como paga</button>' : '')}</div></div>
    <table class="tabela" style="margin-top:14px"><thead><tr><th>Data</th><th>Compra</th><th>Categoria</th><th>Parcela</th><th class="dir">Valor</th></tr></thead><tbody>
    ${f.lancamentos.map((l) => `<tr><td class="num">${fmt.data(l.data)}</td><td>${esc(l.descricao)}</td>
      <td><span class="etiqueta"><span class="bola" style="background:${l.categoria_cor}"></span>${esc(l.categoria)}</span></td>
      <td>${l.parcela_total > 1 ? `${l.parcela_numero}/${l.parcela_total}` : 'à vista'}</td><td class="dir num">${fmt.moeda(l.valor)}</td></tr>`).join('')}
    </tbody></table>
    <div style="text-align:right;margin-top:14px;font-size:18px">Total: <b class="num" style="color:var(--tinta)">${fmt.moeda(f.total)}</b></div>`;
  $('#pagar')?.addEventListener('click', async () => {
    try { await API.post(`/api/faturas/${id}/pagar`, { data_pagamento: hoje() }); avisar('Fatura marcada como paga'); carregar(); } catch (e) { avisar(e.message, true); }
  });
  $('#reabrir')?.addEventListener('click', async () => {
    try { await API.post(`/api/faturas/${id}/reabrir`); avisar('Pagamento desfeito'); carregar(); } catch (e) { avisar(e.message, true); }
  });
}
$('#selCartao').onchange = () => { faturaSel = null; carregarFaturas(); };
$('#listaFaturas').addEventListener('click', (e) => { const tr = e.target.closest('[data-fatura]'); if (tr) mostrarFatura(+tr.dataset.fatura); });
