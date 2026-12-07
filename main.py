import os
import sys
from datetime import date
from pathlib import Path

import requests
from dotenv import load_dotenv

URL = "https://api.deepseek.com/chat/completions"
PROMPT = """Você organiza anotações soltas de um estudante em uma lista de tarefas.
Responda em português, uma tarefa por linha, no formato:
- [prioridade: alta|média|baixa] tarefa (prazo: DD/MM/AAAA ou "sem prazo")
Ordene da maior para a menor prioridade. Não invente tarefas nem prazos.
Hoje é {hoje}; use essa data para interpretar prazos como "amanhã" ou "sexta"."""
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def organizar(anotacoes, chave):	# envia as anotações ao DeepSeek e devolve o texto da resposta
    hoje = f"{DIAS[date.today().weekday()]}, {date.today():%d/%m/%Y}"
    resposta = requests.post(
        URL,
        headers={"Authorization": f"Bearer {chave}"},
        json={
            "model": "deepseek-flash",
            "thinking": {"type": "disabled"},
            "temperature": 0.2,
            "max_tokens": 1000,
            "messages": [
                {"role": "system", "content": PROMPT.format(hoje=hoje)},
                {"role": "user", "content": anotacoes},
            ],
        },
        timeout=60,
    )
    resposta.raise_for_status()
    return resposta.json()["choices"][0]["message"]["content"]


def ler_anotacoes(argumentos):	# lê o arquivo indicado no comando ou, sem ele, o texto colado no terminal
    if argumentos:
        return Path(argumentos[0]).read_text(encoding="utf-8")
    print("Cole suas anotações e finalize com Ctrl+D em uma linha vazia:")
    return sys.stdin.read()


def main():	# lê as anotações no terminal e mostra a lista de tarefas
    load_dotenv()
    anotacoes = ler_anotacoes(sys.argv[1:])
    print("\n" + organizar(anotacoes, os.environ["DEEPSEEK_API_KEY"]))


if __name__ == "__main__":
    main()
