"""
Radar de notícias de mercado: coleta feeds RSS, classifica cada manchete
por tema e sentimento e gera um briefing diário em Markdown.

Uso:
    pip install -r requirements.txt
    python radar.py
    ANTHROPIC_API_KEY=... python radar.py   # classifica com IA em vez de regras
"""

import json
import os
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import feedparser

# Edite esta lista com os feeds que quiser acompanhar
FEEDS = [
    "https://www.infomoney.com.br/feed/",
    "https://g1.globo.com/rss/g1/economia/",
]

TEMAS = {
    "juros": ["selic", "juros", "copom", "taxa"],
    "inflação": ["inflação", "ipca", "preços", "igpm"],
    "câmbio": ["dólar", "câmbio", "real"],
    "fiscal": ["orçamento", "arcabouço", "déficit", "dívida"],
    "empresas": ["resultado", "lucro", "balanço", "ações", "ipo"],
}

SENTIMENTO = {
    "positivo": ["alta", "sobe", "lucro", "recorde", "cresce", "melhora"],
    "negativo": ["queda", "cai", "prejuízo", "crise", "risco", "corte"],
}

SAIDA = Path("saida")


def coletar(feeds: list[str], limite_por_feed: int = 20) -> list[dict]:
    itens = []
    for url in feeds:
        feed = feedparser.parse(url)
        for entrada in feed.entries[:limite_por_feed]:
            itens.append({
                "titulo": entrada.get("title", "").strip(),
                "link": entrada.get("link", ""),
                "fonte": feed.feed.get("title", url),
            })
    # Remove duplicatas pelo título
    vistos, unicos = set(), []
    for item in itens:
        chave = item["titulo"].lower()
        if chave and chave not in vistos:
            vistos.add(chave)
            unicos.append(item)
    return unicos


def classificar_por_regras(titulo: str) -> dict:
    texto = titulo.lower()
    tema = next(
        (t for t, palavras in TEMAS.items() if any(p in texto for p in palavras)),
        "outros",
    )
    pontos = sum(any(p in texto for p in v) and (1 if k == "positivo" else -1)
                 for k, v in SENTIMENTO.items())
    sentimento = "positivo" if pontos > 0 else "negativo" if pontos < 0 else "neutro"
    return {"tema": tema, "sentimento": sentimento}


def classificar_com_ia(titulos: list[str]) -> list[dict] | None:
    chave = os.getenv("ANTHROPIC_API_KEY")
    if not chave:
        return None
    from anthropic import Anthropic

    cliente = Anthropic(api_key=chave)
    lista = "\n".join(f"{i}. {t}" for i, t in enumerate(titulos))
    prompt = (
        "Classifique cada manchete de economia/mercado abaixo. Responda apenas "
        "um JSON, uma lista na mesma ordem, com objetos {\"tema\": ..., "
        "\"sentimento\": ...}. Temas: juros, inflação, câmbio, fiscal, empresas, "
        "outros. Sentimento: positivo, negativo ou neutro.\n\n" + lista
    )
    resposta = cliente.messages.create(
        model="claude-haiku-5-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    try:
        return json.loads(resposta.content[0].text)
    except json.JSONDecodeError:
        return None  # cai para as regras se o formato não vier certo


def gerar_briefing(itens: list[dict], classificacoes: list[dict]) -> str:
    por_tema = defaultdict(list)
    for item, c in zip(itens, classificacoes):
        por_tema[c["tema"]].append((item, c["sentimento"]))

    sentimentos = Counter(c["sentimento"] for c in classificacoes)
    linhas = [
        f"# Briefing de mercado — {datetime.now():%d/%m/%Y}",
        "",
        f"Manchetes analisadas: **{len(itens)}**. "
        f"Positivas: {sentimentos['positivo']}, "
        f"negativas: {sentimentos['negativo']}, "
        f"neutras: {sentimentos['neutro']}.",
    ]
    for tema, entradas in sorted(por_tema.items(), key=lambda x: -len(x[1])):
        linhas += ["", f"## {tema.capitalize()} ({len(entradas)})"]
        for item, sent in entradas[:8]:
            linhas.append(f"- [{item['titulo']}]({item['link']}) — {sent}, {item['fonte']}")
    return "\n".join(linhas)


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    itens = coletar(FEEDS)
    if not itens:
        print("Nenhuma notícia coletada. Verifique os feeds.")
        return

    titulos = [i["titulo"] for i in itens]
    classificacoes = classificar_com_ia(titulos)
    if classificacoes is None or len(classificacoes) != len(itens):
        classificacoes = [classificar_por_regras(t) for t in titulos]

    briefing = gerar_briefing(itens, classificacoes)
    (SAIDA / "briefing.md").write_text(briefing, encoding="utf-8")
    print("Briefing gerado em", (SAIDA / "briefing.md").resolve())


if __name__ == "__main__":
    main()
