# Radar de Mercado (RSS + classificação com IA)

Coleta manchetes de economia e mercado a partir de feeds RSS, classifica cada uma por tema e sentimento e gera um briefing diário em Markdown, pronto para leitura rápida.

## Por que este projeto

Acompanhar notícias é trabalho repetitivo, e o que mais custa é separar o que importa do ruído. Este radar faz essa triagem: agrupa por tema, mostra o tom geral do dia e aponta o link de cada fonte para conferência.

## Como funciona

1. **Coleta:** lê os feeds configurados e remove manchetes duplicadas.
2. **Classificação:** com chave de API, um modelo classifica todas as manchetes em lote e devolve JSON. Sem chave, regras por palavras-chave fazem o mesmo trabalho.
3. **Fallback:** se a resposta do modelo não vier em JSON válido ou com o número certo de itens, o sistema usa as regras.
4. **Briefing:** agrupa por tema, conta sentimentos e lista até oito manchetes por tema com link.

## Como rodar

```bash
pip install -r requirements.txt
python radar.py
```

Para usar classificação por IA:

```bash
export ANTHROPIC_API_KEY=sua_chave
python radar.py
```

Para trocar as fontes, edite a lista `FEEDS` no topo do arquivo.

## Decisões técnicas

- **Lote em vez de uma chamada por manchete.** Uma chamada classifica o dia inteiro, o que reduz custo e latência.
- **Validação da saída.** O código confere se o JSON é válido e se a quantidade bate com a das manchetes antes de usar. Saída fora do formato cai nas regras.
- **Regras como baseline.** Serve para comparar: quando a IA erra e onde as regras acertam, é possível medir.

## Limitações

- Classificação por palavra-chave erra em ironia e contexto. Por exemplo, "queda do desemprego" seria marcada como negativa.
- Não guarda histórico. Para acompanhar tendência de tom ao longo de semanas, o próximo passo é salvar os briefings em banco.

## Próximos passos

- Avaliar a precisão da classificação com um conjunto de 100 manchetes rotuladas à mão
- Salvar os resultados em SQLite e gerar gráfico de sentimento por semana

## Como a IA foi usada no desenvolvimento

[Descreva com suas palavras o que a IA gerou, o que você revisou e o que mudou. Só mantenha exemplos que tenham acontecido de verdade.]

## Stack

Python, feedparser, SDK da Anthropic.
