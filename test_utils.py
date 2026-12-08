"""Testes das funções auxiliares que não precisam de conexão externa."""

import importlib.util
import unittest
from pathlib import Path

# Carrega o módulo auxiliar diretamente para que estes testes não precisem
# inicializar o agente nem conectar com ADK ou Trello.
CAMINHO_UTILS = Path(__file__).resolve().parents[1] / "agenttaskmanager" / "utils.py"
ESPEC = importlib.util.spec_from_file_location("agent_utils", CAMINHO_UTILS)
agent_utils = importlib.util.module_from_spec(ESPEC)
ESPEC.loader.exec_module(agent_utils)

aliases_do_status = agent_utils.aliases_do_status
data_para_trello = agent_utils.data_para_trello
normalizar_texto = agent_utils.normalizar_texto
status_canonico = agent_utils.status_canonico


class TestNormalizacaoDeStatus(unittest.TestCase):
    def test_remove_acentos_e_padroniza_espacos(self):
        self.assertEqual(normalizar_texto("  CONCLUÍDO  "), "concluido")

    def test_reconhece_concluido_com_e_sem_acento(self):
        self.assertEqual(status_canonico("concluído"), "concluido")
        self.assertEqual(status_canonico("CONCLUIDO"), "concluido")

    def test_reconhece_variacoes_de_status(self):
        self.assertEqual(status_canonico("To Do"), "a fazer")
        self.assertEqual(status_canonico("Doing"), "em andamento")
        self.assertEqual(status_canonico("Done"), "concluido")
        self.assertEqual(status_canonico("todas"), "todas")

    def test_rejeita_status_desconhecido(self):
        self.assertIsNone(status_canonico("aguardando"))

    def test_retorna_aliases_de_concluido(self):
        aliases = aliases_do_status("CONCLUÍDO")
        self.assertIn("concluido", aliases)
        self.assertIn("done", aliases)


class TestDataDoTrello(unittest.TestCase):
    def test_converte_data_para_iso_com_meio_dia_utc(self):
        self.assertEqual(
            data_para_trello("2026-12-08"),
            "2026-12-08T12:00:00Z",
        )

    def test_rejeita_data_em_formato_invalido(self):
        with self.assertRaises(ValueError):
            data_para_trello("08/12/2026")


if __name__ == "__main__":
    unittest.main()
