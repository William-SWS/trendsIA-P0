import logging
import os
import sys
import time
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv

URL = "https://api.deepseek.com/chat/completions"
ARQUIVO_LOG = Path(__file__).with_name("app.log")
PROMPT = """Você organiza anotações soltas de um estudante em uma lista de tarefas.
Responda em português, uma tarefa por linha, no formato:
- [prioridade: alta|média|baixa] tarefa (prazo: DD/MM/AAAA ou "sem prazo")
Ordene da maior para a menor prioridade. Não invente tarefas nem prazos.
Hoje é {hoje}; use essa data para interpretar prazos como "amanhã" ou "sexta"."""
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
ERROS_HTTP = {
    401: "Chave de API inválida. Confira DEEPSEEK_API_KEY no arquivo .env.",
    402: "Sem saldo na conta DeepSeek. Adicione créditos e tente de novo.",
    429: "Muitas solicitações em pouco tempo. Aguarde um instante e tente de novo.",
    500: "O DeepSeek teve um erro interno. Tente novamente em alguns minutos.",
    503: "O DeepSeek está sobrecarregado. Tente novamente em alguns minutos.",
}


class ErroDoApp(Exception):	# falha prevista, com mensagem pronta para o usuário
    pass


def carregar_chave():	# lê a chave do ambiente ou do .env, sem nunca exibi-la
    try:
        load_dotenv()
    except (OSError, UnicodeDecodeError):
        raise ErroDoApp("Não consegui ler o arquivo .env. Salve-o como texto UTF-8.")
    chave = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if not chave:
        raise ErroDoApp("Chave de API ausente. Copie .env.example para .env e preencha DEEPSEEK_API_KEY.")
    if not (chave.isascii() and chave.isprintable()):
        raise ErroDoApp("DEEPSEEK_API_KEY tem caracteres inválidos. Copie a chave novamente.")
    return chave


def carregar_config():	# parâmetros opcionais do ambiente; vazio usa o padrão
    try:
        config = {
            "modelo": os.environ.get("DEEPSEEK_MODEL") or "deepseek-flash",
            "temperatura": float(os.environ.get("DEEPSEEK_TEMPERATURE") or 0.2),
            "max_tokens": int(os.environ.get("DEEPSEEK_MAX_TOKENS") or 1000),
            "timeout": float(os.environ.get("DEEPSEEK_TIMEOUT") or 60),
        }
    except ValueError:
        raise ErroDoApp("Configuração inválida: temperatura, max_tokens e timeout precisam ser números.")
    if not (0 <= config["temperatura"] <= 2 and config["max_tokens"] > 0 and 0 < config["timeout"] <= 600):
        raise ErroDoApp("Configuração fora do limite: temperatura de 0 a 2, max_tokens acima de 0, timeout até 600.")
    return config


def ler_anotacoes(argumentos):	# lê o arquivo indicado ou o texto colado e recusa entrada vazia
    if len(argumentos) > 1:
        raise ErroDoApp("Informe um único arquivo. Se o caminho tiver espaços, coloque-o entre aspas.")
    try:
        if argumentos:
            texto = Path(argumentos[0]).read_text(encoding="utf-8")
        else:
            print("Cole suas anotações e finalize com Ctrl+D em uma linha vazia:")
            texto = sys.stdin.read()
    except FileNotFoundError:
        raise ErroDoApp("Arquivo não encontrado. Confira o caminho informado.")	# sem o caminho, que iria para o registro
    except UnicodeDecodeError:
        raise ErroDoApp("A entrada não é um texto UTF-8. Use um arquivo .txt ou .md.")
    except OSError:
        raise ErroDoApp("Não consegui ler a entrada. Verifique se é um arquivo e se você tem permissão.")
    if not texto.strip():
        raise ErroDoApp("Entrada vazia, nada foi enviado. Escreva ao menos uma anotação.")
    return texto


def preparar_solicitacao(anotacoes, hoje, config):	# monta o corpo da requisição com o prompt e a data de hoje
    data = f"{DIAS[hoje.weekday()]}, {hoje:%d/%m/%Y}"
    return {
        "model": config["modelo"],
        "thinking": {"type": "disabled"},
        "temperature": config["temperatura"],
        "max_tokens": config["max_tokens"],
        "messages": [
            {"role": "system", "content": PROMPT.format(hoje=data)},
            {"role": "user", "content": anotacoes},
        ],
    }


def chamar_modelo(corpo, chave, timeout):	# envia ao DeepSeek e traduz falhas de rede e HTTP
    inicio = time.monotonic()
    try:
        resposta = requests.post(URL, headers={"Authorization": f"Bearer {chave}"}, json=corpo, timeout=timeout)
    except requests.Timeout:	# precisa vir antes de ConnectionError: ConnectTimeout é as duas coisas
        raise ErroDoApp("O modelo demorou demais para responder. Tente novamente.")
    except requests.ConnectionError:
        raise ErroDoApp("Não consegui conectar ao modelo. Verifique sua internet.")
    except requests.RequestException:
        raise ErroDoApp("Falha de comunicação com o modelo. Tente novamente.")
    logging.info("resposta http=%s duracao=%.1fs", resposta.status_code, time.monotonic() - inicio)
    if not resposta.ok:
        padrao = f"O modelo recusou a solicitação (HTTP {resposta.status_code})."
        raise ErroDoApp(ERROS_HTTP.get(resposta.status_code, padrao))
    return resposta


def extrair_texto(resposta):	# valida o formato da resposta e devolve só o texto
    try:
        dados = resposta.json()
        escolha = dados["choices"][0]
        texto = escolha["message"]["content"].strip()
        cortada = escolha.get("finish_reason") == "length"
        tokens = (dados.get("usage") or {}).get("total_tokens")
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise ErroDoApp("O modelo respondeu em um formato inesperado. Tente novamente.")
    if not texto:
        raise ErroDoApp("O modelo devolveu uma resposta vazia. Tente novamente.")
    logging.info("tokens=%s cortada=%s", tokens, cortada)
    if cortada:
        texto += "\n\nAviso: a lista foi cortada pelo limite de tamanho. Divida as anotações."
    return texto


def apresentar(texto):	# mostra o resultado ao usuário
    print("\n" + texto)


def configurar_registro():	# grava só metadados em app.log: nunca chave, anotações ou resposta
    try:
        logging.basicConfig(filename=ARQUIVO_LOG, level=logging.INFO, encoding="utf-8",
                            format="%(asctime)s %(levelname)s %(message)s")
    except OSError:
        logging.disable()


def main():	# liga as etapas e encerra com mensagem clara quando algo falha
    configurar_registro()
    try:
        chave = carregar_chave()
        config = carregar_config()
        anotacoes = ler_anotacoes(sys.argv[1:])
        logging.info("inicio %s caracteres=%d", config, len(anotacoes))
        corpo = preparar_solicitacao(anotacoes, date.today(), config)
        apresentar(extrair_texto(chamar_modelo(corpo, chave, config["timeout"])))
        logging.info("concluido")
    except ErroDoApp as erro:
        logging.error("%s", erro)
        sys.exit(f"Erro: {erro}")
    except KeyboardInterrupt:
        logging.info("cancelado pelo usuario")
        sys.exit("\nExecução cancelada.")


if __name__ == "__main__":
    main()
