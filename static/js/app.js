// Front-end of the semantic search (single page, no frameworks).
// Talks to the Flask controller: POST /api/search, GET /api/images, GET /images/<id>.

const form = document.getElementById("form");
const input = document.getElementById("pergunta");
const botao = form.querySelector("button");
const blocoResposta = document.getElementById("resposta");
const mensagem = document.getElementById("mensagem");
const confianca = document.getElementById("confianca");
const pipeline = document.getElementById("pipeline");
const avisoMock = document.getElementById("aviso-mock");
const etapas = document.getElementById("etapas");
const resultados = document.getElementById("resultados");
const tituloResultados = document.getElementById("titulo-resultados");
const verCatalogo = document.getElementById("ver-catalogo");
const stats = document.getElementById("stats");
const ficha = document.getElementById("ficha");

const NOME_INTENCAO = {
  count_all: "contar todas as imagens",
  count_filtered: "contar imagens com filtro",
  list_all: "listar todas as imagens",
  list_filtered: "listar imagens com filtro",
  group_category: "contar por categoria",
  group_origin: "contar por origem",
  most_recent: "imagens mais recentes",
};
const NOME_TIPO = { count: "contagem", list: "lista", group: "agrupamento" };

function criar(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined && texto !== null) el.textContent = texto;
  return el;
}

function maiuscula(texto) {
  return texto ? texto.charAt(0).toUpperCase() + texto.slice(1) : "";
}

function classeCategoria(categoria) {
  return { "vegetação": "vegetacao", "água": "agua", "solo exposto": "solo" }[categoria] || "";
}

function nomeArquivo(caminho) {
  return (caminho || "").split("/").pop();
}

/* ------------------------------------------------------------ resumo */
function mostrarStats(imagens) {
  stats.innerHTML = "";
  const contar = (campo) => imagens.reduce((acc, img) => {
    acc[img[campo]] = (acc[img[campo]] || 0) + 1;
    return acc;
  }, {});
  const itens = [[imagens.length, "imagens no PostgreSQL"]];
  for (const [nome, n] of Object.entries(contar("category"))) itens.push([n, maiuscula(nome)]);
  for (const [nome, n] of Object.entries(contar("origin"))) itens.push([n, maiuscula(nome)]);

  for (const [numero, rotulo] of itens) {
    const li = criar("li");
    li.append(criar("strong", "", String(numero)), criar("span", "", rotulo));
    stats.appendChild(li);
  }
}

/* ------------------------------------------------------- cards e ficha */
function abrirFicha(item) {
  const imagem = document.getElementById("ficha-imagem");
  imagem.src = item.url;
  imagem.alt = `Imagem de ${item.category} obtida por ${item.origin}`;
  document.getElementById("ficha-titulo").textContent =
    `${maiuscula(item.category)} · ${maiuscula(item.origin)} · ${item.date}`;

  const lista = document.getElementById("ficha-lista");
  lista.innerHTML = "";
  const campos = [
    ["ID no banco", `#${item.id}`],
    ["Categoria", maiuscula(item.category)],
    ["Data da imagem", item.date],
    ["Origem", maiuscula(item.origin)],
    ["Arquivo da imagem", `images/${item.path}`],
  ];
  for (const [rotulo, valor] of campos) {
    lista.append(criar("dt", "", rotulo), criar("dd", rotulo === "Arquivo da imagem" ? "mono" : "", valor));
  }
  document.getElementById("ficha-abrir").href = item.url;
  ficha.showModal();
}

document.getElementById("ficha-fechar").addEventListener("click", () => ficha.close());
ficha.addEventListener("click", (evento) => {
  if (evento.target === ficha) ficha.close(); // clique fora da ficha
});

function renderizarCards(imagens, titulo) {
  resultados.innerHTML = "";
  tituloResultados.textContent = titulo;

  for (const item of imagens) {
    const card = criar("button", "card");
    card.type = "button";
    card.setAttribute("aria-label", `Abrir ficha: ${item.category}, ${item.origin}, ${item.date}`);

    const img = document.createElement("img");
    img.src = item.url;
    img.alt = "";
    img.loading = "lazy";

    const info = criar("div", "card-info");
    const selos = criar("div", "card-selos");
    selos.append(
      criar("span", `selo cat-${classeCategoria(item.category)}`, item.category),
      criar("span", "selo", item.origin)
    );
    const linhaData = criar("p", "card-data");
    linhaData.append(criar("strong", "", item.date), criar("span", "", `#${item.id}`));

    info.append(selos, linhaData, criar("p", "card-arquivo", nomeArquivo(item.path)));
    card.append(img, info);
    card.addEventListener("click", () => abrirFicha(item));
    resultados.appendChild(card);
  }
}

async function mostrarCatalogo() {
  verCatalogo.classList.add("escondido");
  try {
    const imagens = await (await fetch("/api/images")).json();
    if (!Array.isArray(imagens)) throw new Error(imagens.error || "resposta inválida");
    mostrarStats(imagens);
    renderizarCards(imagens, `Catálogo de imagens (${imagens.length})`);
  } catch (erro) {
    tituloResultados.textContent = "Não foi possível carregar o catálogo.";
  }
}

verCatalogo.addEventListener("click", () => {
  blocoResposta.classList.add("escondido");
  pipeline.classList.add("escondido");
  input.value = "";
  history.replaceState(null, "", window.location.pathname);
  mostrarCatalogo();
});

/* ------------------------------------------- etapas do motor (fluxograma) */
function etapa(numero, titulo, onde) {
  const li = criar("li", "etapa");
  const cabeca = criar("div", "etapa-cabeca");
  cabeca.append(criar("span", "etapa-numero", String(numero)), criar("h3", "", titulo));
  if (onde) cabeca.append(criar("code", "etapa-onde", onde));
  const corpo = criar("div", "etapa-corpo");
  li.append(cabeca, corpo);
  etapas.appendChild(li);
  return corpo;
}

function linha(rotulo, valor) {
  const div = criar("div", "linha");
  div.append(criar("span", "rotulo", rotulo));
  const texto = Array.isArray(valor) ? (valor.length ? valor.join("  ·  ") : "(nenhum)") : (valor ?? "(nenhum)");
  div.appendChild(criar("code", "", String(texto)));
  return div;
}

function fichas(rotulo, valores, classe) {
  const caixa = criar("div", "tokens");
  caixa.append(criar("span", "rotulo", rotulo));
  if (!valores || !valores.length) caixa.append(criar("span", "vazio", "nenhum"));
  for (const v of valores || []) caixa.append(criar("span", `token ${classe || ""}`, v));
  return caixa;
}

function renderizarEtapas(dados, pergunta) {
  const d = dados.debug || {};
  etapas.innerHTML = "";
  pipeline.classList.remove("escondido");
  // MOCK: a faixa amarela aparece enquanto o backend responder debug.mock = true.
  // Quando o SearchEngine real entrar no lugar do mock, ela some sozinha (não precisa mexer aqui).
  avisoMock.classList.toggle("escondido", !d.mock);

  // 1 — entrada
  etapa(1, "Entrada do usuário", "templates/index.html → app.py · POST /api/search")
    .append(criar("p", "citacao", `“${pergunta}”`));

  // 2 — pré-processamento
  if (d.tokens) {
    const c = etapa(2, "Pré-processamento: tokens normalizados", "PreprocessingService");
    c.append(
      criar("p", "explica", "Extração das datas (dd/mm/aaaa) → minúsculas → tokenização (spaCy) → correção ortográfica → remoção de stopwords (NLTK)."),
      linha("datas encontradas", d.dates || []),
      fichas("Tokens:", d.tokens)
    );
  }

  // 3 — filtros
  if (d.filters) {
    const f = d.filters;
    const valores = [
      ...(f.categories || []).map((v) => `categoria = ${v}`),
      ...(f.origins || []).map((v) => `origem = ${v}`),
      ...(f.dates || []).map((v) => `data = ${v}`),
      ...(f.years || []).map((v) => `ano = ${v}`),
    ];
    const c = etapa(3, "Extração de filtros (vão para o WHERE da SQL)", "SlotExtractorService");
    c.append(fichas("Filtros:", valores, "filtro"));
  }

  // 4 — embedding
  if (d.embedding) {
    const e = d.embedding;
    const c = etapa(4, "Embedding da frase (média dos vetores Word2Vec)", "EmbeddingService");
    c.append(
      criar("p", "explica", `Cada palavra vira um vetor de ${e.dimensions} dimensões; o vetor da frase é a média elemento a elemento. Palavras de filtro e fora do vocabulário são ignoradas.`),
      fichas("Palavras usadas:", e.words_used),
      fichas("Ignoradas:", e.words_ignored, "ignorada")
    );
    if (e.preview && e.preview.length) {
      const maior = Math.max(...e.preview.map((v) => Math.abs(v)), 0.0001);
      const grafico = criar("div", "vetor");
      e.preview.forEach((valor, i) => {
        const col = criar("div", "vetor-col");
        col.title = `dimensão ${i + 1}: ${valor}`;
        const barra = criar("span", valor < 0 ? "neg" : "pos");
        barra.style.height = `${(Math.abs(valor) / maior) * 50}%`;
        col.append(barra);
        grafico.append(col);
      });
      c.append(grafico, linha(`primeiros ${e.preview.length} de ${e.dimensions} valores`, `[${e.preview.join(", ")}, …]`));
    } else {
      c.append(criar("p", "explica alerta", "Nenhuma palavra sobrou para gerar o embedding."));
    }
  }

  // 5 — cosseno
  if (d.references) {
    const c = etapa(5, "Similaridade de cosseno com as frases de referência", "SimilarityService");
    const limiar = d.threshold ?? 0;
    const tabela = criar("div", "refs");
    d.references.forEach((ref, i) => {
      const vencedora = i === 0 && ref.score >= limiar;
      const item = criar("div", vencedora ? "ref vencedora" : "ref");
      const topo = criar("div", "ref-topo");
      topo.append(criar("span", "ref-frase", `“${ref.example}”`), criar("strong", "ref-cos", ref.score.toFixed(3)));
      const barra = criar("div", "barra");
      const preenchido = document.createElement("span");
      preenchido.style.width = `${Math.max(0, Math.min(100, ref.score * 100))}%`;
      const marca = criar("i", "limiar");
      marca.style.left = `${limiar * 100}%`;
      marca.title = `limiar ${limiar}`;
      barra.append(preenchido, marca);
      item.append(topo, barra, criar("span", "ref-base", `intenção: ${NOME_INTENCAO[ref.intent] || ref.intent}`));
      if (vencedora) item.append(criar("span", "ref-selo", "maior similaridade"));
      tabela.appendChild(item);
    });
    c.append(
      criar("p", "explica", `cos(a, b) = Σ aᵢ·bᵢ / (√Σ aᵢ² · √Σ bᵢ²). A linha vertical marca o limiar (${limiar}).`),
      tabela
    );
    if (!d.intent) {
      c.append(criar("p", "explica alerta", `Maior similaridade abaixo do limiar ${limiar}: a pergunta não é respondida.`));
    }
  }

  // 6 — SQL e resposta
  const c6 = etapa(6, "SQL parametrizada e resposta", "PostgreSQL");
  if (d.sql) {
    c6.append(
      linha("intenção escolhida", d.intent ? `${NOME_INTENCAO[d.intent] || d.intent} (${NOME_TIPO[d.kind] || d.kind})` : null),
      criar("pre", "sql-box", d.sql),
      linha("parâmetros", d.params && Object.keys(d.params).length ? JSON.stringify(d.params) : "nenhum")
    );
  } else {
    c6.append(criar("p", "explica", "Nenhuma SQL foi executada."));
  }
  c6.append(criar("p", "resposta-final", dados.answer));
}

/* ------------------------------------------------------------------ busca */
function mostrarConfianca(dados) {
  const d = dados.debug || {};
  confianca.classList.remove("escondido", "baixa");
  if (typeof d.score !== "number") {
    confianca.classList.add("escondido");
    return;
  }
  confianca.textContent = `cosseno: ${d.score.toFixed(3)}`;
  if (!d.intent) confianca.classList.add("baixa");
}

async function buscar(pergunta) {
  botao.disabled = true;
  blocoResposta.classList.remove("escondido");
  mensagem.textContent = "Processando…";
  confianca.classList.add("escondido");

  try {
    const resposta = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: pergunta }),
    });
    const dados = await resposta.json();

    if (!resposta.ok || dados.error) {
      mensagem.textContent = dados.error || "Erro ao buscar.";
      pipeline.classList.add("escondido");
      return;
    }

    mensagem.textContent = dados.answer;
    mostrarConfianca(dados);
    renderizarEtapas(dados, pergunta);

    if (dados.images && dados.images.length) {
      renderizarCards(dados.images, `Resultado da busca (${dados.images.length} ${dados.images.length === 1 ? "imagem" : "imagens"})`);
    } else {
      resultados.innerHTML = "";
      tituloResultados.textContent = "Esta pergunta não lista imagens";
    }
    verCatalogo.classList.remove("escondido");
    history.replaceState(null, "", `?q=${encodeURIComponent(pergunta)}`);
  } catch (erro) {
    mensagem.textContent = "Não foi possível falar com o servidor.";
    pipeline.classList.add("escondido");
  } finally {
    botao.disabled = false;
  }
}

form.addEventListener("submit", (evento) => {
  evento.preventDefault();
  const pergunta = input.value.trim();
  if (pergunta) buscar(pergunta);
});

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    input.value = chip.dataset.pergunta;
    buscar(chip.dataset.pergunta);
  });
});

/* ---------------------------------------------------------------- início */
// Link direto: /?q=quantas imagens existem   (&ficha=1 abre a primeira imagem)
async function iniciar() {
  const parametros = new URLSearchParams(window.location.search);
  const pergunta = (parametros.get("q") || "").trim();

  await mostrarCatalogo();
  if (pergunta) {
    input.value = pergunta;
    await buscar(pergunta);
  }
  if (parametros.has("ficha")) {
    const primeiro = resultados.querySelector(".card");
    if (primeiro) primeiro.click();
  }
}

iniciar();
