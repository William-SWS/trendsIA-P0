import unittest
from datetime import date
from unittest import mock

import requests

import main


def resposta_falsa(status=200, corpo=None):	# imita a resposta HTTP sem tocar na rede
    resposta = mock.Mock(ok=status < 400, status_code=status)
    resposta.json.return_value = corpo
    return resposta


class TestesSimulados(unittest.TestCase):
    def falha(self, trecho, funcao, *args):	# confere que a função falha com a mensagem esperada
        with self.assertRaisesRegex(main.ErroDoApp, trecho):
            funcao(*args)

    def test_credencial_ausente(self):	# chave vazia não chega a ser enviada
        with mock.patch.object(main, "load_dotenv"), mock.patch.dict(main.os.environ, {"DEEPSEEK_API_KEY": " "}):
            self.falha("ausente", main.carregar_chave)

    def test_entrada_vazia_e_arquivo_inexistente(self):	# nenhum dos dois segue adiante
        with mock.patch.object(main.sys, "stdin") as stdin, mock.patch("builtins.print"):
            stdin.read.return_value = "  \n"
            self.falha("vazia", main.ler_anotacoes, [])
        self.falha("não encontrado", main.ler_anotacoes, ["nao-existe.md"])

    def test_solicitacao_leva_anotacoes_e_data(self):	# o prompt recebe o dia da semana certo
        with mock.patch.dict(main.os.environ, {}, clear=True):
            config = main.carregar_config()
        corpo = main.preparar_solicitacao("entregar sexta", date(2026, 12, 7), config)
        self.assertIn("segunda, 07/12/2026", corpo["messages"][0]["content"])
        self.assertEqual(corpo["messages"][1]["content"], "entregar sexta")

    def test_erros_http(self):	# inclui credencial inválida (401)
        for status, trecho in [(401, "inválida"), (402, "saldo"), (503, "sobrecarregado"), (418, "HTTP 418")]:
            with mock.patch.object(main.requests, "post", return_value=resposta_falsa(status)):
                self.falha(trecho, main.chamar_modelo, {}, "chave-falsa", 60)

    def test_falhas_de_rede(self):	# timeout e queda de conexão têm mensagens próprias
        casos = [(requests.ConnectTimeout, "demorou"), (requests.ConnectionError, "conectar")]
        for excecao, trecho in casos:
            with mock.patch.object(main.requests, "post", side_effect=excecao):
                self.falha(trecho, main.chamar_modelo, {}, "chave-falsa", 60)

    def test_resposta_vazia_ou_inesperada(self):	# formato errado não vira traceback
        for corpo in [None, {}, {"choices": []}, {"choices": [{"message": {"content": None}}]}]:
            self.falha("inesperado", main.extrair_texto, resposta_falsa(corpo=corpo))
        vazia = {"choices": [{"message": {"content": "  "}}]}
        self.falha("vazia", main.extrair_texto, resposta_falsa(corpo=vazia))

    def test_resposta_valida_e_cortada(self):	# avisa quando o limite de tokens corta a lista
        escolha = {"message": {"content": "- tarefa"}, "finish_reason": "stop"}
        self.assertEqual(main.extrair_texto(resposta_falsa(corpo={"choices": [escolha]})), "- tarefa")
        escolha["finish_reason"] = "length"
        self.assertIn("cortada", main.extrair_texto(resposta_falsa(corpo={"choices": [escolha]})))

    def test_configuracao_do_ambiente(self):	# aceita valores válidos e recusa os inválidos
        with mock.patch.dict(main.os.environ, {"DEEPSEEK_MAX_TOKENS": "50", "DEEPSEEK_TEMPERATURE": "1"}, clear=True):
            config = main.carregar_config()
        self.assertEqual((config["max_tokens"], config["temperatura"]), (50, 1.0))
        invalidos = [("DEEPSEEK_MAX_TOKENS", "muito"), ("DEEPSEEK_TEMPERATURE", "9"), ("DEEPSEEK_TIMEOUT", "nan")]
        for nome, valor in invalidos:
            with mock.patch.dict(main.os.environ, {nome: valor}, clear=True):
                self.falha("Configuração", main.carregar_config)

    def test_registro_sem_chave_nem_conteudo(self):	# o log não pode vazar segredo nem anotações
        corpo = {"choices": [{"message": {"content": "tarefa-secreta"}}], "usage": {"total_tokens": 7}}
        with mock.patch.object(main, "configurar_registro"), mock.patch.object(main, "load_dotenv"), \
             mock.patch.dict(main.os.environ, {"DEEPSEEK_API_KEY": "chave-secreta"}, clear=True), \
             mock.patch.object(main, "ler_anotacoes", return_value="anotação-secreta"), \
             mock.patch.object(main.requests, "post", return_value=resposta_falsa(corpo=corpo)), \
             mock.patch("builtins.print"), self.assertLogs(level="INFO") as registro:
            main.main()
        texto = "\n".join(registro.output)
        self.assertIn("tokens=7", texto)
        self.assertNotIn("secreta", texto)


if __name__ == "__main__":
    unittest.main()
