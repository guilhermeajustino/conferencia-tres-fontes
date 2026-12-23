# Conferência de três fontes

[English](README.en.md) · [Página do caso](https://guilhermeajustino.github.io/conferencia/?lang=pt) · Portfólio: [guilhermeajustino.github.io](https://guilhermeajustino.github.io)

O relógio de ponto, a aprovação do gestor e a folha deveriam dizer a mesma coisa. Este pipeline cruza as três, encontra quem não fecha, sugere a causa e calcula o valor em jogo.

Todos os dados são fictícios e gerados pelo próprio projeto.

```mermaid
flowchart LR
  A[ponto.csv] --> B
  C[aprovacoes.csv] --> B
  D[folha.csv] --> B
  B["Bronze<br>cópia fiel"] --> P["Prata<br>tipos, matrícula,<br>duplicadas, quarentena"]
  P --> O["Ouro<br>uma linha por pessoa<br>e causa provável"]
  O --> Q{"Checagens de<br>qualidade"}
  Q -->|passou| R[divergencias.csv<br>relatorio.md]
  Q -->|falhou| X[para sem publicar]
```

## Como rodar

```bash
pip install -r requirements.txt
python src/gerar_dados.py   # cria as fontes fictícias
python src/pipeline.py      # gera output/relatorio.md
python -m unittest discover -s tests
```

O resultado de exemplo já está em [`output/relatorio.md`](output/relatorio.md).

## O que as fontes têm de problema

Como em dados reais, cada uma fala de um jeito:

| Fonte | Particularidade | Tratamento na prata |
|---|---|---|
| Ponto | batidas reenviadas e crachás sem cadastro | duplicadas contam uma vez; desconhecidos vão para quarentena |
| Aprovações | matrícula `MAT-1001` e data `dd/mm/aaaa` | padroniza matrícula e data |
| Folha | separada por `;`, vírgula decimal, zeros à esquerda | converte os tipos e **mantém** linhas repetidas, que podem ser pagamento em dobro |

## Regras de causa provável

Da mais específica para a mais genérica ([`sql/03_ouro.sql`](sql/03_ouro.sql)):

| Causa | Sinal |
|---|---|
| Hora extra em dobro | mesma rubrica lançada duas vezes |
| Aprovação sem ponto | horas aprovadas em dia sem marcação |
| Gestor aprovou menos | aprovado abaixo do ponto em algum dia |
| Plantão não pago | trabalhou sábado e não há rubrica de plantão |
| Feriado não pago | trabalhou feriado e não há rubrica de feriado |
| Falta não descontada | pago acima do aprovado, exatamente pelos dias de falta |
| Diferença sem explicação | pago diferente do aprovado sem outra explicação |

## Como sei que funciona

O gerador planta os erros e grava um gabarito que o pipeline não lê. Os testes conferem que, em 30 meses sorteados, ele aponta **exatamente** esses casos, sem alarme falso em um mês limpo. Também verificam que nada some no caminho e que um dado impossível interrompe a execução.

## Limites

- O teste prova que as regras são consistentes com os erros que eu simulei, não que cobrem tudo o que acontece em uma folha real.
- Valor-hora simples, sem adicionais, DSR ou impostos.
- Um mês por execução e jornada de 8 h de segunda a sexta.
