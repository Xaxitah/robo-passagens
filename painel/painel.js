"use strict";
const LIMITE = 17000, FUSO = "America/Campo_Grande", HORARIOS = [0, 2, 5, 12, 18], DIAS_A_VISTA = 6;
const AEROPORTOS = { FRA: "Frankfurt", HAJ: "Hannover", HAM: "Hamburgo", BER: "Berlim" };
const CIDADES = {
  ...AEROPORTOS, BSB: "Brasília", GRU: "São Paulo (Guarulhos)", CGH: "São Paulo (Congonhas)", VCP: "Campinas",
  GIG: "Rio de Janeiro (Galeão)", SDU: "Rio de Janeiro (Santos Dumont)", CNF: "Belo Horizonte", CWB: "Curitiba",
  POA: "Porto Alegre", SSA: "Salvador", REC: "Recife", FOR: "Fortaleza", ASU: "Assunção", LIS: "Lisboa", OPO: "Porto",
  MAD: "Madri", BCN: "Barcelona", CDG: "Paris", ORY: "Paris (Orly)", AMS: "Amsterdã", BRU: "Bruxelas", LHR: "Londres",
  ZRH: "Zurique", GVA: "Genebra", VIE: "Viena", MUC: "Munique", DUS: "Düsseldorf", FCO: "Roma", MXP: "Milão",
  LIN: "Milão (Linate)", IST: "Istambul", CPH: "Copenhague", ADD: "Adis Abeba", DOH: "Doha", DXB: "Dubai",
};
// Mesmos endereços de robo/config.py; conferidos em 30/12/2026: abrem com 2 pessoas.
const curta = d => d.slice(2).replaceAll("-", "");
const OUTROS_SITES = {
  Skyscanner: (p, a) => `https://www.skyscanner.com.br/transporte/passagens-aereas/cgr/${a.toLowerCase()}/${curta(p.ida)}/${curta(p.volta)}/?adultsv2=2&cabinclass=economy`,
  Decolar: (p, a) => `https://www.decolar.com/shop/flights/results/roundtrip/CGR/${a}/${p.ida}/${p.volta}/2/0/0`,
  Kayak: (p, a) => `https://www.kayak.com.br/flights/CGR-${a}/${p.ida}/${p.volta}/2adults`,
};

const apelido = c => (CIDADES[c] || c).replace(/^.*\((.*)\)$/, "$1");
const reais = n => "R$\u00a0" + Math.round(n).toLocaleString("pt-BR");
const ddmm = d => `${d.slice(8, 10)}/${d.slice(5, 7)}`;
const ddmmaaaa = d => `${ddmm(d)}/${d.slice(0, 4)}`;
const hojeEm = (dias = 0) => new Date(Date.now() - dias * 864e5).toLocaleDateString("en-CA", { timeZone: FUSO });
const semana = (d, tamanho) => new Date(d + "T12:00:00Z").toLocaleDateString("pt-BR", { weekday: tamanho, timeZone: "UTC" }).replace(".", "");
const diaDe = l => l.quando.slice(0, 10), horaDe = l => l.quando.slice(11, 16);
const nomeDoDia = d => d === hojeEm() ? "Hoje" : d === hojeEm(1) ? "Ontem" : semana(d, "short")[0].toUpperCase() + semana(d, "short").slice(1);
const bilhetesDe = l => l.pares.flatMap(par => (par.voos || []).map(voo => ({ par, voo }))).sort((a, b) => a.voo.preco - b.voo.preco);
const menorDe = leituras => { const p = leituras.flatMap(bilhetesDe).map(b => b.voo.preco); return p.length ? Math.min(...p) : null; };

function el(nome, atributos = {}, ...filhos) {
  const e = document.createElement(nome);
  for (const [k, v] of Object.entries(atributos)) {
    if (k === "onclick" || k === "onchange") e[k] = v;
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...filhos.filter(f => f != null && f !== false));
  return e;
}
function aviao() {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS(s.namespaceURI, "path");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("aria-hidden", "true");
  p.setAttribute("d", "M21.500 12c0-.8-.7-1.500-1.500-1.500h-5.300L10.500 3.500H8.700l2.100 7H6L4.500 8.500H3l1 3.500-1 3.500h1.500L6 13.500h4.800l-2.100 7h1.800l4.200-7H20c.8 0 1.500-.7 1.500-1.500z");
  s.append(p); return s;
}

let leituras = [], teste = "", dia, atual, filtro = "";

const carimbo = l => el("p", { class: "atualizado" }, `Atualizado em ${ddmmaaaa(diaDe(l))} ${horaDe(l)}`);

function escolherDia(d, foco) {
  dia = d;
  atual = leituras.filter(l => diaDe(l) === d).at(-1);
  desenhar(foco);
}

function secaoDias() {
  const dias = [...new Set(leituras.map(diaDe))].reverse(), vista = dias.slice(0, DIAS_A_VISTA);
  return el("section", { "aria-labelledby": "t-dia" }, el("h2", { id: "t-dia" }, "1. Escolha o dia"), carimbo(leituras.at(-1)), el("p", { class: "miudo" }, "Embaixo de cada dia está o menor preço que o robô viu."),
    el("div", { class: "opcoes" },
      ...vista.map(d => {
        const menor = menorDe(leituras.filter(l => diaDe(l) === d));
        return el("button", { id: "dia-" + d, "aria-pressed": String(d === dia), onclick: () => escolherDia(d, "dia-" + d) },
          `${nomeDoDia(d)} ${ddmm(d)}`, el("small", {}, menor ? reais(menor) : "sem preço"));
      }),
      dias.length > DIAS_A_VISTA && el("label", { class: "outro" }, "Outro dia",
        el("select", { id: "outro-dia", onchange: e => { if (e.target.value) escolherDia(e.target.value, "outro-dia"); } },
          el("option", { value: "" }, "Escolher na lista"),
          ...dias.slice(DIAS_A_VISTA).map(d => el("option", { value: d, selected: d === dia }, `${semana(d, "long")}, ${ddmmaaaa(d)}`))))));
}

function secaoHoras() {
  const doDia = leituras.filter(l => diaDe(l) === dia);
  return el("section", { "aria-labelledby": "t-hora" }, el("h2", { id: "t-hora" }, "2. Escolha a hora"), carimbo(doDia.at(-1)),
    el("div", { class: "opcoes horas" }, ...HORARIOS.map(h => {
      const l = doDia.find(x => x.horario === h), menor = l && menorDe([l]);
      return el("button", { id: "hora-" + h, disabled: !l, "aria-pressed": l ? String(l === atual) : null,
        onclick: () => { atual = l; desenhar("hora-" + h); } },
        `${h}h`, el("small", {}, menor ? reais(menor) : l ? "sem preço" : "sem leitura"));
    })));
}

function quandoVoo(texto, base) {
  const d = texto.slice(0, 10), dias = Math.round((new Date(d) - new Date(base)) / 864e5);
  return `${texto.slice(11, 16)} de ${ddmm(d)}${dias === 1 ? " (dia seguinte)" : dias > 1 ? ` (${dias} dias depois)` : ""}`;
}

function bilhete({ par, voo }, melhor) {
  const dentro = voo.preco <= LIMITE, classe = melhor ? "melhor" : dentro ? "dentro" : "";
  const google = /^https:\/\/www\.google\.com\//.test(par.link || "") && par.link;
  const site = (nome, href, c) => el("a", { class: c, href, target: "_blank", rel: "noopener noreferrer" }, nome);
  const min = String(voo.duracao_min % 60).padStart(2, "0");
  const linhas = [
    ["Companhia", voo.companhias.join(", ")],
    ["Sai", quandoVoo(voo.saida, par.ida)],
    ["Chega", quandoVoo(voo.chegada, par.ida)],
    voo.duracao_min && ["Duração", `${Math.floor(voo.duracao_min / 60)}h${min}`],
    [voo.escalas.length === 1 ? "Parada" : "Paradas", voo.escalas.map(c => CIDADES[c] || c).join(", ") || "voo direto"],
  ].filter(l => l && l[1]);
  return el("li", { class: "bilhete" },
    el("div", { class: "corpo" },
      el("span", { class: "selo " + classe }, melhor ? "Melhor opção" : dentro ? "Dentro do limite" : "Acima do limite"),
      el("div", { class: "rota" }, el("span", { class: "cidade" }, "Campo Grande"), aviao(), el("span", { class: "cidade" }, AEROPORTOS[voo.aeroporto] || voo.aeroporto)),
      el("p", { class: "datas" }, "Vai ", el("b", {}, ddmm(par.ida)), ", volta ", el("b", {}, ddmm(par.volta))),
      ...voo.troca_aeroporto.map(([chega, sai]) => el("p", { class: "troca" }, `Atenção, troca de aeroporto: chega em ${apelido(chega)} e sai de ${apelido(sai)}`))),
    el("div", { class: "canhoto" }, el("div", {}, el("span", {}, "Para os dois"), el("p", { class: "valor" }, reais(voo.preco))),
      google && site("Ver no Google Voos", google, "principal")),
    el("div", { class: "detalhe" }, el("details", {}, el("summary", {}, "Horários da ida e outros sites"),
        el("dl", {}, ...linhas.flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)])),
        el("p", { class: "miudo" }, "Os horários da volta aparecem no site."),
        el("div", { class: "sites" }, ...Object.entries(OUTROS_SITES).map(([n, f]) => site(n, f(par, voo.aeroporto), "site"))),
        el("p", { class: "miudo" }, "Nestes sites o preço pode aparecer por pessoa ou só da ida. Confira o total dos dois."))));
}

function secaoBilhetes() {
  const todos = bilhetesDe(atual), visiveis = todos.filter(b => !filtro || b.voo.aeroporto === filtro);
  const comErro = atual.pares.filter(p => p.erro), completa = leituras.filter(l => l.horario === 5 && l.pares.some(p => p.voos)).at(-1);
  const lidos = atual.pares.length - comErro.length;
  const semVoo = Object.keys(AEROPORTOS).filter(a => (!filtro || a === filtro) && !todos.some(b => b.voo.aeroporto === a));
  const s = el("section", { "aria-labelledby": "t-bilhetes" },
    el("h2", { id: "t-bilhetes" }, `3. Veja os preços de ${semana(dia, "long")}, ${ddmm(dia)}, às ${atual.horario}h`),
    carimbo(atual),
    el("div", { class: "opcoes filtro", role: "group", "aria-label": "Aeroporto de chegada" },
      ...[["", "Todos"], ...Object.entries(AEROPORTOS)].map(([c, n]) =>
        el("button", { id: "filtro-" + c, "aria-pressed": String(c === filtro), onclick: () => { filtro = c; desenhar("filtro-" + c); } }, n))));
  if (!lidos) {
    s.append(el("p", { class: "recado" }, comErro.some(p => p.erro.startsWith("acabaram"))
      ? "Acabaram as buscas grátis do mês. O robô volta a olhar quando elas forem renovadas."
      : "Não consegui ver os preços nesta hora. Escolha outra hora ou outro dia."));
    return s;
  }
  if (atual.pares.length === 1)
    s.append(el("div", { class: "nota" }, `Nesta hora o robô olhou só a volta de ${ddmm(atual.pares[0].volta)}.`,
      completa && el("button", { id: "completa", onclick: () => { dia = diaDe(completa); atual = completa; desenhar("hora-5"); } }, `Ver todas as datas (${nomeDoDia(diaDe(completa)).toLowerCase()}, ${ddmm(diaDe(completa))}, às 5h)`)));
  if (comErro.length)
    s.append(el("p", { class: "nota" }, "Não consegui ver: " + comErro.map(p => `ida ${ddmm(p.ida)} e volta ${ddmm(p.volta)}`).join("; ") + "."));
  if (visiveis.length) s.append(el("ul", { class: "bilhetes" }, ...visiveis.map(b => bilhete(b, b === todos[0] && b.voo.preco <= LIMITE))));
  if (semVoo.length) s.append(el("p", { class: visiveis.length ? "faltou" : "recado" }, `Não encontrei voo nesta busca para ${semVoo.map(a => AEROPORTOS[a]).join(", ").replace(/, ([^,]*)$/, " e $1")}.`));
  return s;
}

function desenhar(foco) {
  const ultima = leituras.at(-1), parado = Date.now() - new Date(ultima.quando) > 26 * 36e5;
  document.getElementById("atualizado").textContent = `Atualizado em ${ddmmaaaa(diaDe(ultima))} ${horaDe(ultima)}`;
  document.getElementById("painel").replaceChildren(...[
    parado && el("p", { class: "nota" }, "O robô não faz uma leitura nova há mais de um dia. Estes preços podem estar velhos."),
    teste && el("p", { class: "recado" }, teste),
    secaoDias(), secaoHoras(), secaoBilhetes()].filter(Boolean));
  if (foco) document.getElementById(foco)?.focus({ preventScroll: true });
}

function recado(texto) { document.getElementById("painel").replaceChildren(el("p", { class: "recado" }, texto)); }

async function ler(arquivo, padrao) {
  const r = await fetch("dados/" + arquivo, { cache: "no-cache" });
  if (r.status === 404) return padrao;
  if (!r.ok) throw new Error(arquivo);
  return r.json();
}

(async () => {
  try {
    leituras = await ler("historico.json", []);
  } catch { return recado("Não consegui abrir os preços agora. Confira a internet e tente de novo."); }
  if (!leituras.length) return recado("O robô ainda não fez a primeira leitura. Volte mais tarde.");
  teste = (await ler("teste.json", {}).catch(() => ({}))).texto || "";
  escolherDia(diaDe(leituras.at(-1)));
})();
