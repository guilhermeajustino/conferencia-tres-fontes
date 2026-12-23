"""Roda bronze -> prata -> ouro, valida a qualidade e grava o resultado em output/."""
import csv
import pathlib
import sys

import duckdb

RAIZ = pathlib.Path(__file__).resolve().parents[1]
TOLERANCIA = 0.25  # horas
ROTULOS = {
    "HORA_EXTRA_EM_DOBRO": "Hora extra em dobro", "APROVACAO_SEM_PONTO": "Aprovação sem ponto",
    "GESTOR_APROVOU_MENOS": "Gestor aprovou menos", "PLANTAO_NAO_PAGO": "Plantão não pago",
    "FERIADO_NAO_PAGO": "Feriado não pago", "FALTA_NAO_DESCONTADA": "Falta não descontada",
    "AJUSTE_MANUAL": "Diferença sem explicação",
}

# cada consulta deve dar zero; se nao der, nada e publicado
CHECAGENS = {
    "folha sem pessoa fora do ponto": "SELECT count(*) FROM prata_pessoas WHERE matricula NOT IN (SELECT matricula FROM prata_ponto)",
    "aprovacao de quem nao esta na folha": "SELECT count(*) FROM prata_aprovacoes WHERE matricula NOT IN (SELECT matricula FROM prata_pessoas)",
    "batida com horas negativas ou acima de 16h": "SELECT count(*) FROM prata_ponto WHERE horas <= 0 OR horas > 16",
    "horas de folha negativas": "SELECT count(*) FROM prata_folha WHERE horas < 0",
    "pessoa repetida no resultado": "SELECT count(*) - count(DISTINCT matricula) FROM ouro_conferencia",
    "pessoa perdida entre prata e ouro": "SELECT (SELECT count(*) FROM prata_pessoas) - (SELECT count(*) FROM ouro_conferencia)",
}


class QualidadeError(Exception):
    """Uma regra de qualidade falhou: melhor parar do que publicar numero errado."""


def executar(dados: pathlib.Path = RAIZ / "data", saida: pathlib.Path = RAIZ / "output") -> dict:
    con = duckdb.connect()
    for arquivo in sorted((RAIZ / "sql").glob("*.sql")):
        sql = arquivo.read_text(encoding="utf-8")
        con.execute(sql.replace("{raw}", (dados / "raw").as_posix()).replace("{tolerancia}", str(TOLERANCIA)))

    um = lambda q: con.execute(q).fetchone()[0]
    falhas = {nome: n for nome, q in CHECAGENS.items() if (n := um(q))}
    if falhas:
        raise QualidadeError(f"checagens reprovadas: {falhas}")

    resumo = {
        "batidas_recebidas": um("SELECT count(*) FROM bronze_ponto"),
        "batidas_validas": um("SELECT count(*) FROM prata_ponto"),
        "batidas_em_quarentena": um("SELECT count(*) FROM quarentena_ponto"),
        "pessoas": um("SELECT count(*) FROM ouro_conferencia"),
        "divergencias": um("SELECT count(*) FROM ouro_conferencia WHERE causa IS NOT NULL"),
        "pago_a_mais": um("SELECT coalesce(sum(impacto) FILTER (WHERE causa IS NOT NULL AND impacto > 0), 0) FROM ouro_conferencia"),
        "pago_a_menos": um("SELECT coalesce(-sum(impacto) FILTER (WHERE causa IS NOT NULL AND impacto < 0), 0) FROM ouro_conferencia"),
    }
    resumo["batidas_duplicadas"] = resumo["batidas_recebidas"] - resumo["batidas_validas"] - resumo["batidas_em_quarentena"]

    linhas = con.execute("""SELECT matricula, nome, ponto, aprovado, pago, causa, impacto FROM ouro_conferencia
                            WHERE causa IS NOT NULL ORDER BY abs(impacto) DESC, matricula""").fetchall()
    saida.mkdir(parents=True, exist_ok=True)
    with open(saida / "divergencias.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["matricula", "nome", "horas_ponto", "horas_aprovadas", "horas_pagas", "causa_provavel", "impacto_reais"])
        w.writerows(linhas)
    (saida / "relatorio.md").write_text(relatorio(resumo, linhas), encoding="utf-8")
    resumo["linhas"] = linhas
    return resumo


def relatorio(r: dict, linhas: list) -> str:
    brl = lambda v: f"R$ {v:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    out = [
        "# Fechamento conferido (dados fictícios)", "",
        f"- Pessoas conferidas: **{r['pessoas']}**",
        f"- Com divergência: **{r['divergencias']}**",
        f"- Pago a mais: **{brl(r['pago_a_mais'])}**",
        f"- Pago a menos: **{brl(r['pago_a_menos'])}**",
        f"- Batidas: {r['batidas_recebidas']} recebidas, {r['batidas_validas']} válidas, "
        f"{r['batidas_duplicadas']} duplicadas, {r['batidas_em_quarentena']} em quarentena", "",
        "| Pessoa | Ponto | Aprovado | Pago | Causa provável | Impacto |",
        "|---|---:|---:|---:|---|---:|",
    ]
    out += [f"| {n} ({m}) | {p:g} h | {a:g} h | {g:g} h | {ROTULOS[c]} | {brl(i)} |" for m, n, p, a, g, c, i in linhas]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    try:
        r = executar()
    except QualidadeError as erro:
        sys.exit(str(erro))
    print(f"{r['pessoas']} pessoas conferidas, {r['divergencias']} divergências. Veja output/relatorio.md")
