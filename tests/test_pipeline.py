import csv
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from gerar_dados import gerar  # noqa: E402
from pipeline import QualidadeError, executar  # noqa: E402


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dados = pathlib.Path(self.tmp.name) / "data"
        self.saida = pathlib.Path(self.tmp.name) / "output"

    def gabarito(self):
        with open(self.dados / "gabarito.csv", encoding="utf-8") as f:
            return {int(l["matricula"]): l["causa"] for l in csv.DictReader(f)}

    def test_acha_exatamente_os_erros_plantados_em_varios_meses_sorteados(self):
        for semente in range(30):
            with self.subTest(semente=semente):
                gerar(self.dados, semente=semente)
                r = executar(self.dados, self.saida)
                achado = {linha[0]: linha[5] for linha in r["linhas"]}
                self.assertEqual(achado, self.gabarito())

    def test_mes_sem_erro_nao_gera_alarme_falso(self):
        gerar(self.dados, por_erro=0)
        self.assertEqual(executar(self.dados, self.saida)["divergencias"], 0)

    def test_duplicadas_e_desconhecidos_sao_contados_e_nao_somem(self):
        gerar(self.dados)
        r = executar(self.dados, self.saida)
        self.assertEqual(r["batidas_duplicadas"], 25)
        self.assertEqual(r["batidas_em_quarentena"], 3)

    def test_rodar_de_novo_da_o_mesmo_resultado(self):
        gerar(self.dados)
        primeiro = executar(self.dados, self.saida)
        self.assertEqual(primeiro, executar(self.dados, self.saida))

    def test_dado_impossivel_interrompe_o_pipeline(self):
        gerar(self.dados)
        with open(self.dados / "raw" / "aprovacoes.csv", "a", encoding="utf-8") as f:
            f.write("MAT-5555,03/11/2026,8\n")
        with self.assertRaises(QualidadeError):
            executar(self.dados, self.saida)


if __name__ == "__main__":
    unittest.main()
