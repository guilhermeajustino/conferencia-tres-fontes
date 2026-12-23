"""Gera as tres fontes (ficticias) de um mes, com ruido e erros plantados de proposito.

O gabarito vai para data/gabarito.csv e so os testes o leem: o pipeline nao o conhece.
"""
import csv
import datetime as dt
import pathlib
import random

ANO, MES = 2026, 11
FERIADOS = {dt.date(2026, 11, 2): "Finados", dt.date(2026, 11, 20): "Consciência Negra"}
NOMES = "Alice Bento Caio Dora Enzo Flora Gael Helena Igor Julia Kaio Lara Mauro Nina Otto Paula Rita Saulo Tais Vera".split()
SOBRENOMES = "Almeida Barros Campos Duarte Esteves Freitas Guerra Lopes Moraes Nogueira Peixoto Rezende".split()
ERROS = ["HORA_EXTRA_EM_DOBRO", "PLANTAO_NAO_PAGO", "FERIADO_NAO_PAGO", "FALTA_NAO_DESCONTADA",
         "GESTOR_APROVOU_MENOS", "APROVACAO_SEM_PONTO", "AJUSTE_MANUAL"]


def gerar(destino: pathlib.Path, semente: int = 42, pessoas: int = 120, por_erro: int = 2) -> None:
    r = random.Random(semente)
    bruto = destino / "raw"
    bruto.mkdir(parents=True, exist_ok=True)
    dias = [dt.date(ANO, MES, d) for d in range(1, 31)]
    uteis = [d for d in dias if d.weekday() < 5 and d not in FERIADOS]
    sabados = [d for d in dias if d.weekday() == 5]

    gente = {}
    for i in range(pessoas):
        mat = 1001 + i
        ponto = {d: 8 for d in uteis}                      # horas por dia
        if r.random() < .35:
            for d in r.sample(uteis, r.randint(2, 5)):
                ponto[d] = 8 + r.choice([1, 2])
        falta = None
        if r.random() < .15:
            falta = r.choice(uteis)
            del ponto[falta]
        if r.random() < .20:
            ponto[r.choice(sabados)] = 6
        if r.random() < .18:
            ponto[dt.date(2026, 11, 20)] = 8
        gente[mat] = {"nome": f"{r.choice(NOMES)} {r.choice(SOBRENOMES)}", "valor_hora": r.choice([18, 21, 24, 28, 32]),
                      "ponto": ponto, "aprovado": dict(ponto), "falta": falta}

    def folha_correta(p):
        linhas = {"NORMAL": 0, "EXTRA": 0, "PLANTAO": 0, "FERIADO": 0}
        for d, h in p["aprovado"].items():
            if d in FERIADOS:
                linhas["FERIADO"] += h
            elif d.weekday() == 5:
                linhas["PLANTAO"] += h
            else:
                linhas["NORMAL"] += min(h, 8)
                linhas["EXTRA"] += max(h - 8, 0)
        return [[k, v] for k, v in linhas.items() if v]

    elegivel = {
        "HORA_EXTRA_EM_DOBRO": lambda p: any(h > 8 and d.weekday() < 5 and d not in FERIADOS for d, h in p["ponto"].items()),
        "PLANTAO_NAO_PAGO": lambda p: any(d.weekday() == 5 for d in p["ponto"]),
        "FERIADO_NAO_PAGO": lambda p: any(d in FERIADOS for d in p["ponto"]),
        "FALTA_NAO_DESCONTADA": lambda p: p["falta"] is not None,
        "APROVACAO_SEM_PONTO": lambda p: p["falta"] is not None,
    }
    livres, gabarito = list(gente), {}
    for erro in ERROS:
        candidatos = [m for m in livres if elegivel.get(erro, lambda p: p["falta"] is None)(gente[m])]
        for mat in r.sample(candidatos, min(por_erro, len(candidatos))):
            livres.remove(mat)
            gabarito[mat] = erro

    folha = {}
    for mat, p in gente.items():
        erro = gabarito.get(mat)
        if erro == "GESTOR_APROVOU_MENOS":
            p["aprovado"][r.choice([d for d in p["aprovado"] if d in uteis])] -= 4
        if erro == "APROVACAO_SEM_PONTO":
            p["aprovado"][p["falta"]] = 8
        linhas = folha_correta(p)
        if erro == "HORA_EXTRA_EM_DOBRO":
            linhas += [l for l in linhas if l[0] == "EXTRA"]
        if erro == "PLANTAO_NAO_PAGO":
            linhas = [l for l in linhas if l[0] != "PLANTAO"]
        if erro == "FERIADO_NAO_PAGO":
            linhas = [l for l in linhas if l[0] != "FERIADO"]
        if erro == "FALTA_NAO_DESCONTADA":
            linhas[0][1] += 8
        if erro == "AJUSTE_MANUAL":
            linhas[0][1] += r.choice([4, -4])
        folha[mat] = linhas

    # fonte 1: relogio de ponto (matricula crua, com batidas duplicadas e matriculas desconhecidas)
    batidas = []
    for mat, p in gente.items():
        for d, h in p["ponto"].items():
            entra = dt.datetime.combine(d, dt.time(8)) + dt.timedelta(minutes=r.randint(-10, 10))
            intervalo = 60 if h >= 8 else 0
            sai = entra + dt.timedelta(hours=h, minutes=intervalo)
            batidas.append([mat, d.isoformat(), f"{entra:%H:%M}", f"{sai:%H:%M}", intervalo])
    batidas += r.sample(batidas, 25)                                        # reenvio do relogio
    batidas += [[9999, "2026-11-10", "08:00", "17:00", 60] for _ in range(3)]  # cracha sem cadastro
    r.shuffle(batidas)
    escrever(bruto / "ponto.csv", ["matricula", "data", "entrada", "saida", "intervalo_min"], batidas)

    # fonte 2: aprovacao do gestor (outro formato de matricula e de data)
    escrever(bruto / "aprovacoes.csv", ["matricula", "data", "horas_aprovadas"],
             [[f"MAT-{m}", f"{d:%d/%m/%Y}", h] for m, p in gente.items() for d, h in sorted(p["aprovado"].items())])

    # fonte 3: folha (ponto e virgula, virgula decimal, zeros a esquerda)
    escrever(bruto / "folha.csv", ["matricula", "nome", "rubrica", "horas", "valor_hora"],
             [[f"{m:06d}", gente[m]["nome"], rub, f"{h},00", f"{gente[m]['valor_hora']},00"] for m in gente for rub, h in folha[m]], ";")

    escrever(bruto / "feriados.csv", ["data", "nome"], [[d.isoformat(), n] for d, n in FERIADOS.items()])
    escrever(destino / "gabarito.csv", ["matricula", "causa"], sorted(gabarito.items()))


def escrever(caminho, cabecalho, linhas, sep=","):
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=sep, lineterminator="\n")
        w.writerow(cabecalho)
        w.writerows(linhas)


if __name__ == "__main__":
    gerar(pathlib.Path(__file__).resolve().parents[1] / "data")
    print("dados gerados em data/")
