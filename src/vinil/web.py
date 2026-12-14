"""Interface web do Vinil: um disco de vinil com capa, lados e encarte.

Objeto único, sem cabeçalho+cartões+tabela: à esquerda a capa quadrada com
o disco preto saindo dela e girando devagar; à direita as faixas do Lado A
e do Lado B; embaixo o encarte com os créditos, os controles e o Markdown
gerado. Fontes do sistema, nenhum CDN, tudo servido de 127.0.0.1.
"""

from __future__ import annotations

PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 431 Vinil — cada lançamento, um lado do disco</title>
<style>
  :root{
    --papel:#f4ead8; --papel2:#eadfc6; --tinta:#241d14; --suave:#6b5d45;
    --laranja:#c8502e; --laranja2:#a83e20; --verde:#3f5a4c; --disco:#171512;
  }
  *{box-sizing:border-box}
  body{
    margin:0; color:var(--tinta);
    font-family:Georgia,"Times New Roman",serif;
    background:
      repeating-linear-gradient(0deg, rgba(107,93,69,.05) 0 1px, transparent 1px 5px),
      radial-gradient(1100px 600px at 20% -10%, #fbf4e2, var(--papel) 60%, var(--papel2));
    min-height:100vh; padding:34px 22px 60px;
  }
  .palco{max-width:1120px;margin:0 auto}
  .topo{display:grid;grid-template-columns:minmax(300px,460px) 1fr;gap:56px;align-items:start}
  @media (max-width:860px){.topo{grid-template-columns:1fr;gap:34px}}

  /* ---- capa quadrada com o disco saindo ---- */
  .capa-wrap{position:relative;padding-right:19%}
  .capa{
    position:relative;z-index:2;aspect-ratio:1/1;border-radius:4px;
    background:
      linear-gradient(160deg, rgba(255,255,255,.35), transparent 42%),
      linear-gradient(150deg,#e8b04b 0%, var(--laranja) 58%, var(--laranja2) 100%);
    box-shadow:0 24px 44px rgba(36,29,20,.35), inset 0 0 0 1px rgba(36,29,20,.25);
    padding:7% 8%;display:flex;flex-direction:column;color:#fdf6e3;overflow:hidden;
  }
  .capa .selo{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;
    letter-spacing:.28em;text-transform:uppercase;opacity:.92}
  .capa h1{margin:.08em 0 0;font-size:clamp(56px,9vw,92px);line-height:.95;
    letter-spacing:.01em;font-weight:900;text-shadow:0 2px 0 rgba(36,29,20,.28)}
  .capa .slogan{font-style:italic;font-size:clamp(16px,2.4vw,21px);margin-top:.5em;max-width:15em}
  .capa .rodape{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;
    font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;letter-spacing:.14em;
    text-transform:uppercase}
  .adesivo{
    position:absolute;right:6%;bottom:19%;width:104px;height:104px;border-radius:50%;
    background:var(--verde);color:#fdf6e3;display:flex;flex-direction:column;
    align-items:center;justify-content:center;text-align:center;transform:rotate(-9deg);
    box-shadow:0 6px 14px rgba(36,29,20,.35);font-size:11px;line-height:1.25;padding:10px;
    font-family:ui-monospace,Menlo,Consolas,monospace;text-transform:uppercase;letter-spacing:.06em;
  }
  .adesivo b{font-size:26px;line-height:1}
  .disco{
    position:absolute;z-index:1;top:3%;right:0;width:88%;aspect-ratio:1/1;border-radius:50%;
    background:
      radial-gradient(circle at 34% 30%, rgba(255,255,255,.20), transparent 42%),
      repeating-radial-gradient(circle, #211d17 0 2px, var(--disco) 2px 5px);
    box-shadow:0 20px 38px rgba(36,29,20,.45);
    animation:girar 14s linear infinite;
  }
  .disco .rotulo{
    position:absolute;inset:31%;border-radius:50%;background:var(--laranja);color:#fdf6e3;
    display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;
    text-align:center;box-shadow:inset 0 0 0 2px rgba(253,246,227,.5);
  }
  .disco .rotulo b{font-size:clamp(15px,2.6vw,22px);letter-spacing:.12em}
  .disco .rotulo span{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px}
  .disco .furo{position:absolute;left:50%;top:50%;width:14px;height:14px;border-radius:50%;
    background:var(--papel);transform:translate(-50%,-50%);box-shadow:inset 0 0 0 2px rgba(36,29,20,.4)}
  .disco .ponto{position:absolute;left:50%;top:5.5%;width:9px;height:9px;border-radius:50%;
    background:#e8b04b;transform:translateX(-50%)}
  @keyframes girar{to{transform:rotate(360deg)}}
  @media (prefers-reduced-motion:reduce){.disco{animation:none}}

  /* ---- lados e faixas ---- */
  .lados h2{margin:0 0 2px;font-size:30px;letter-spacing:.02em}
  .lados .sub{color:var(--suave);font-style:italic;margin:0 0 20px}
  .lado{margin-bottom:26px}
  .lado h3{
    margin:0 0 10px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;
    letter-spacing:.3em;text-transform:uppercase;color:var(--laranja2);
    border-bottom:2px solid var(--tinta);padding-bottom:6px;display:flex;justify-content:space-between;
  }
  .lado h3 span{color:var(--suave);letter-spacing:.08em}
  ol.faixas{list-style:none;margin:0;padding:0}
  ol.faixas li{
    display:flex;gap:12px;align-items:baseline;padding:7px 2px;
    border-bottom:1px dotted rgba(107,93,69,.55);
  }
  .num{font-family:ui-monospace,Menlo,Consolas,monospace;font-weight:700;color:var(--laranja2);
    min-width:2.2em}
  .faixa{flex:1}
  .faixa .escopo{font-variant:small-caps;font-weight:700}
  .faixa .grupo{color:var(--suave);font-style:italic;font-size:.92em}
  .autor{color:var(--suave);font-size:.92em;white-space:nowrap}
  .hash{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.82em;color:var(--suave)}
  .aviso{
    background:#fdf0d5;border:1.5px dashed var(--laranja2);border-radius:4px;
    padding:12px 16px;margin-bottom:24px;
  }
  .aviso b{color:var(--laranja2);text-transform:uppercase;letter-spacing:.12em;font-size:13px;
    font-family:ui-monospace,Menlo,Consolas,monospace}
  .aviso ul{margin:8px 0 2px;padding-left:20px}

  /* ---- encarte ---- */
  .encarte{
    margin-top:44px;background:#fbf4e2;border:1px solid rgba(107,93,69,.45);border-radius:4px;
    box-shadow:0 14px 30px rgba(36,29,20,.18);padding:28px 30px 32px;
    background-image:repeating-linear-gradient(0deg, rgba(107,93,69,.045) 0 1px, transparent 1px 26px);
  }
  .encarte h2{margin:0 0 4px;font-size:24px}
  .encarte .sub{color:var(--suave);font-style:italic;margin:0 0 18px}
  .controles{display:grid;grid-template-columns:170px 1fr;gap:14px 18px;align-items:start}
  @media (max-width:700px){.controles{grid-template-columns:1fr}}
  label{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;letter-spacing:.14em;
    text-transform:uppercase;color:var(--suave);display:block;margin-bottom:6px}
  input,textarea{
    width:100%;font:inherit;color:var(--tinta);background:rgba(255,255,255,.65);
    border:1px solid rgba(107,93,69,.6);border-radius:3px;padding:9px 11px;
  }
  textarea{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;line-height:1.55;
    min-height:150px;resize:vertical}
  .botoes{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}
  button{
    font:inherit;cursor:pointer;border-radius:999px;padding:9px 20px;
    border:1.5px solid var(--tinta);background:transparent;color:var(--tinta);
  }
  button.principal{background:var(--laranja);border-color:var(--laranja2);color:#fdf6e3;font-weight:700}
  button:hover{filter:brightness(1.07)}
  .erro{color:var(--laranja2);font-weight:700;margin-top:12px;min-height:1.2em}
  .creditos{display:grid;grid-template-columns:1fr 1fr;gap:8px 40px;margin:22px 0 6px}
  @media (max-width:700px){.creditos{grid-template-columns:1fr}}
  .creditos h3{margin:0 0 8px;font-size:17px}
  .creditos ul{margin:0;padding-left:18px;line-height:1.65}
  pre.markdown{
    margin:20px 0 0;background:#241d14;color:#f4ead8;border-radius:4px;padding:20px 22px;
    overflow:auto;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:13px;line-height:1.6;
    max-height:460px;white-space:pre-wrap;word-break:break-word;
  }
  footer{max-width:1120px;margin:30px auto 0;color:var(--suave);font-style:italic;font-size:14px;
    display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
</style>
</head>
<body>
<main class="palco">
  <div class="topo">
    <div class="capa-wrap">
      <div class="disco" aria-hidden="true">
        <div class="ponto"></div>
        <div class="rotulo"><b>VINIL</b><span id="rotulo-versao">v2.4.0</span><span>lado A · 33⅓</span></div>
        <div class="furo"></div>
      </div>
      <section class="capa">
        <div class="selo">ARA 431 · prensagem local</div>
        <h1>Vinil</h1>
        <p class="slogan">Cada lançamento, um lado do disco.</p>
        <div class="adesivo" id="adesivo"><b>1</b> mudança incompatível</div>
        <div class="rodape"><span>notas de lançamento</span><span>estéreo · local</span></div>
      </section>
    </div>

    <section class="lados">
      <h2 id="titulo-versao">Versão 2.4.0</h2>
      <p class="sub" id="subtitulo">carregando as faixas…</p>
      <div class="aviso" id="aviso" hidden>
        <b>Atenção — mudanças incompatíveis</b>
        <ul id="aviso-lista"></ul>
      </div>
      <div class="lado">
        <h3>Lado A <span>o que chega</span></h3>
        <ol class="faixas" id="lado-a"></ol>
      </div>
      <div class="lado">
        <h3>Lado B <span>o que se conserta e se organiza</span></h3>
        <ol class="faixas" id="lado-b"></ol>
      </div>
    </section>
  </div>

  <section class="encarte">
    <h2>Encarte</h2>
    <p class="sub">Cole os commits (um por linha: <code>hash|autor|AAAA-MM-DD|assunto</code>,
      ou só o assunto) ou aponte para um repositório/arquivo local. Nada sai desta máquina:
      a leitura do Git é somente leitura — sem rede, sem push, sem tag.</p>
    <div class="controles">
      <div>
        <label for="versao">Versão</label>
        <input id="versao" value="2.4.0" autocomplete="off">
        <label for="caminho" style="margin-top:14px">Ou caminho local</label>
        <input id="caminho" placeholder="/home/voce/projeto" autocomplete="off">
      </div>
      <div>
        <label for="commits">Commits</label>
        <textarea id="commits" spellcheck="false"></textarea>
      </div>
    </div>
    <div class="botoes">
      <button class="principal" id="gerar">Gerar notas</button>
      <button id="exemplo">Voltar ao exemplo</button>
      <button id="copiar">Copiar Markdown</button>
      <button id="baixar">Baixar .md</button>
    </div>
    <p class="erro" id="erro" role="alert"></p>

    <div class="creditos">
      <div>
        <h3>Créditos</h3>
        <ul id="creditos"></ul>
      </div>
      <div>
        <h3>Ficha técnica</h3>
        <ul id="ficha"></ul>
      </div>
    </div>
    <pre class="markdown" id="markdown"></pre>
  </section>
</main>
<footer>
  <span>ARA 431 Vinil — gerador local de notas de lançamento.</span>
  <span>Servido só em 127.0.0.1 · nenhum dado sai da máquina.</span>
</footer>

<script>
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g,
  c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let markdownAtual = "";

function faixa(commit, numero){
  const escopo = commit.escopo ? `<span class="escopo">${esc(commit.escopo)}:</span> ` : "";
  const hash = commit.hash_curto ? ` <span class="hash">${esc(commit.hash_curto)}</span>` : "";
  return `<li><span class="num">${numero}</span>
    <span class="faixa">${escopo}${esc(commit.descricao)}
      <span class="grupo">· ${esc(commit.rotulo.toLowerCase())}</span>${hash}</span>
    <span class="autor">${esc(commit.autor)}</span></li>`;
}

function renderizar(d){
  markdownAtual = d.markdown;
  const est = d.estatisticas;
  $("titulo-versao").textContent = "Versão " + d.versao;
  $("rotulo-versao").textContent = "v" + d.versao;
  const periodo = est.periodo.length ? ` · ${est.periodo[0]} a ${est.periodo[1]}` : "";
  $("subtitulo").textContent =
    `${est.total_commits} faixas (commits) · ${est.total_autores} autores${periodo}`;
  $("adesivo").innerHTML = `<b>${est.breaking}</b> mudança${est.breaking === 1 ? "" : "s"} incompatível${est.breaking === 1 ? "" : "eis"}`;
  $("aviso").hidden = !d.breaking.length;
  $("aviso-lista").innerHTML = d.breaking.map(c =>
    `<li>${c.escopo ? "<b>" + esc(c.escopo) + ":</b> " : ""}${esc(c.descricao)}` +
    (c.detalhe_breaking ? ` — ${esc(c.detalhe_breaking)}` : "") + "</li>").join("");

  const ladoA = [], ladoB = [];
  for (const grupo of d.grupos){
    const destino = (grupo.tipo === "feat" || grupo.tipo === "perf") ? ladoA : ladoB;
    destino.push(...grupo.commits);
  }
  $("lado-a").innerHTML = ladoA.map((c, i) => faixa(c, "A" + (i + 1))).join("")
    || '<li><span class="faixa grupo">silêncio neste lado.</span></li>';
  $("lado-b").innerHTML = ladoB.map((c, i) => faixa(c, "B" + (i + 1))).join("")
    || '<li><span class="faixa grupo">silêncio neste lado.</span></li>';

  $("creditos").innerHTML = d.autores.map(a =>
    `<li>${esc(a.autor)} — ${a.commits} ${a.commits === 1 ? "commit" : "commits"}</li>`).join("");
  const porTipo = Object.entries(est.por_tipo)
    .map(([t, n]) => `${t}: ${n}`).join(" · ");
  $("ficha").innerHTML = [
    `Por tipo: ${esc(porTipo)}`,
    `Mudanças incompatíveis: ${est.breaking}`,
    `Convencionais: ${est.convencionais} de ${est.total_commits} (${est.percentual_convencional}%)`,
    est.escopos.length ? `Escopos: ${esc(est.escopos.join(", "))}` : "Sem escopos",
  ].map(x => `<li>${x}</li>`).join("");
  $("markdown").textContent = d.markdown;
  $("erro").textContent = "";
}

async function pedir(url, opcoes){
  const resp = await fetch(url, opcoes);
  const dados = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(dados.erro || ("erro " + resp.status));
  return dados;
}

async function carregarExemplo(){
  try{
    const d = await pedir("/api/exemplo");
    $("versao").value = d.versao;
    $("commits").value = d.texto_exemplo;
    $("caminho").value = "";
    renderizar(d);
  }catch(e){ $("erro").textContent = e.message; }
}

$("gerar").addEventListener("click", async () => {
  const corpo = {versao: $("versao").value.trim()};
  const caminho = $("caminho").value.trim();
  if (caminho) corpo.caminho = caminho; else corpo.texto = $("commits").value;
  try{
    renderizar(await pedir("/api/gerar", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(corpo)}));
  }catch(e){ $("erro").textContent = e.message; }
});
$("exemplo").addEventListener("click", carregarExemplo);
$("copiar").addEventListener("click", async () => {
  try{ await navigator.clipboard.writeText(markdownAtual);
       $("erro").textContent = "Markdown copiado."; }
  catch(e){ $("erro").textContent = "Não consegui copiar; selecione o texto do encarte."; }
});
$("baixar").addEventListener("click", () => {
  const blob = new Blob([markdownAtual], {type: "text/markdown"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "notas-" + ($("versao").value.trim() || "versao") + ".md";
  a.click(); URL.revokeObjectURL(a.href);
});
carregarExemplo();
</script>
</body>
</html>
"""
