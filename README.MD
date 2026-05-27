# Fundamentus BotCity Scraper

Projeto de hiperautomação para webscraping no Fundamentus usando BotCity Web + Docker.

## O que este projeto faz

- Acessa a listagem pública do Fundamentus em `resultado.php`.
- Extrai a tabela principal com indicadores das ações.
- Opcionalmente acessa páginas de detalhe em `detalhes.php?papel={ticker}`.
- Gera arquivos CSV, JSON, HTML bruto e screenshots.

## Estrutura de saída

Os arquivos gerados ficam em `output/`:

- `fundamentus_resultado.csv`
- `fundamentus_resultado.json`
- `fundamentus_detalhes.csv`
- `fundamentus_detalhes.json`
- `raw/resultado.html`
- `details/<ticker>.html`
- `screenshots/*.png`

## Configuração

1. Copie o arquivo de ambiente:
   ```bash
   cp .env.example .env
   ```

2. Ajuste os tickers desejados no `.env`:
   ```env
   FUNDAMENTUS_DETAIL_TICKERS=PETR4,VALE3,BBAS3,ITUB4
   ```

3. Se quiser coletar só a listagem principal:
   ```env
   FUNDAMENTUS_COLLECT_DETAILS=false
   ```

## Execução com Docker

```bash
docker compose down --rmi local --volumes --remove-orphans
docker compose build --no-cache
docker compose up
```

## Observações

- O parser da listagem usa `pandas.read_html`, então depende da presença da tabela HTML na página.
- O parser de detalhes mapeia pares chave/valor encontrados nas tabelas do papel.
- Se o site alterar os rótulos, os nomes de campos podem precisar de ajuste.
- Sempre valide política de uso e frequência de acesso antes de escalar a automação.