import os
import sys
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv

URL = "https://api.deepseek.com/chat/completions"
TIMEOUT = 60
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
        raise ErroDoApp(f"Arquivo não encontrado: {argumentos[0]}")
    except UnicodeDecodeError:
        raise ErroDoApp("A entrada não é um texto UTF-8. Use um arquivo .txt ou .md.")
    except OSError:
        raise ErroDoApp("Não consegui ler a entrada. Verifique se é um arquivo e se você tem permissão.")
    if not texto.strip():
        raise ErroDoApp("Entrada vazia, nada foi enviado. Escreva ao menos uma anotação.")
    return texto


def preparar_solicitacao(anotacoes, hoje):	# monta o corpo da requisição com o prompt e a data de hoje
    data = f"{DIAS[hoje.weekday()]}, {hoje:%d/%m/%Y}"
    return {
        "model": "deepseek-flash",
        "thinking": {"type": "disabled"},
        "temperature": 0.2,
        "max_tokens": 1000,
        "messages": [
            {"role": "system", "content": PROMPT.format(hoje=data)},
            {"role": "user", "content": anotacoes},
        ],
    }


def chamar_modelo(corpo, chave):	# envia ao DeepSeek e traduz falhas de rede e HTTP
    try:
        resposta = requests.post(URL, headers={"Authorization": f"Bearer {chave}"}, json=corpo, timeout=TIMEOUT)
    except requests.Timeout:	# precisa vir antes de ConnectionError: ConnectTimeout é as duas coisas
        raise ErroDoApp("O modelo demorou demais para responder. Tente novamente.")
    except requests.ConnectionError:
        raise ErroDoApp("Não consegui conectar ao modelo. Verifique sua internet.")
    except requests.RequestException:
        raise ErroDoApp("Falha de comunicação com o modelo. Tente novamente.")
    if not resposta.ok:
        padrao = f"O modelo recusou a solicitação (HTTP {resposta.status_code})."
        raise ErroDoApp(ERROS_HTTP.get(resposta.status_code, padrao))
    return resposta


def extrair_texto(resposta):	# valida o formato da resposta e devolve só o texto
    try:
        escolha = resposta.json()["choices"][0]
        texto = escolha["message"]["content"].strip()
        cortada = escolha.get("finish_reason") == "length"
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise ErroDoApp("O modelo respondeu em um formato inesperado. Tente novamente.")
    if not texto:
        raise ErroDoApp("O modelo devolveu uma resposta vazia. Tente novamente.")
    if cortada:
        texto += "\n\nAviso: a lista foi cortada pelo limite de tamanho. Divida as anotações."
    return texto


def apresentar(texto):	# mostra o resultado ao usuário
    print("\n" + texto)


def main():	# liga as etapas e encerra com mensagem clara quando algo falha
    try:
        chave = carregar_chave()
        anotacoes = ler_anotacoes(sys.argv[1:])
        corpo = preparar_solicitacao(anotacoes, date.today())
        apresentar(extrair_texto(chamar_modelo(corpo, chave)))
    except ErroDoApp as erro:
        sys.exit(f"Erro: {erro}")
    except KeyboardInterrupt:
        sys.exit("\nExecução cancelada.")


if __name__ == "__main__":
    main()
