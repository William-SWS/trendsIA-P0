# Organizador de anotações

Programa de terminal que transforma anotações soltas em uma lista de tarefas com prioridade e prazo, usando o DeepSeek.

## Problema

Um estudante que anota recados de aulas e reuniões precisa transformar esse texto livre em tarefas organizadas, porque prazos e prioridades se perdem no meio das anotações.

**Por que um LLM:** as anotações não seguem formato fixo. Entender "até sexta" ou "qualquer hora" exige interpretar linguagem, o que regras fixas fariam mal.

## Funcionamento

1. Carrega a chave de API do ambiente ou do arquivo `.env`.
2. Lê as anotações de um arquivo ou do texto colado no terminal.
3. Envia ao DeepSeek (API REST `/chat/completions`, modelo `deepseek-flash`) junto com a data de hoje.
4. Valida a resposta e mostra a lista.

## Instalação

Requer [Git](https://git-scm.com/downloads) e [uv](https://docs.astral.sh/uv/getting-started/installation/). O uv baixa o Python 3.14 se ele não estiver instalado e instala as dependências (`requests` e `python-dotenv`).

```bash
git clone https://github.com/William-SWS/trendsIA-P0.git
cd trendsIA-P0
uv sync
```

## Configuração

1. Crie uma chave em [platform.deepseek.com](https://platform.deepseek.com/api_keys). A conta precisa ter saldo.
2. Copie o arquivo de exemplo:
   ```bash
   cp .env.example .env
   ```
3. Preencha o `.env`:
   ```
   DEEPSEEK_API_KEY=sua-chave
   ```

O `.env` é ignorado pelo Git. Nunca publique sua chave.

## Execução

```bash
uv run main.py anotacoes.txt   # lê um arquivo de texto UTF-8
uv run main.py                 # cole o texto e finalize com Ctrl+D (no Windows, Ctrl+Z e Enter)
```

Coloque o caminho entre aspas se ele tiver espaços.

## Exemplo

Entrada:

```
reunião da pesquisa: mandar o gráfico de latência pro orientador até sexta
comprar caderno
prova de redes dia 15/12, revisar camada de transporte
qualquer hora organizar a pasta de downloads
```

Saída obtida em uma execução real em 06/12/2026 (o texto pode variar entre execuções):

```
- [prioridade: alta] mandar o gráfico de latência pro orientador (prazo: 11/12/2026)
- [prioridade: alta] revisar camada de transporte para a prova de redes (prazo: 15/12/2026)
- [prioridade: baixa] comprar caderno (prazo: sem prazo)
- [prioridade: baixa] organizar a pasta de downloads (prazo: sem prazo)
```

## Erros tratados

O programa encerra com uma mensagem em português (código de saída 1) nestes casos: entrada vazia, arquivo inexistente ou ilegível, chave ausente ou inválida, falta de saldo, excesso de solicitações, serviço indisponível, falha de conexão, timeout (60 s) e resposta vazia ou em formato inesperado.

## Testes

### Simulados (sem chamada ao DeepSeek, sem chave)

```bash
uv run python -m unittest -v
```

Cobrem validação da entrada, montagem da solicitação, credencial ausente, erros HTTP (incluindo 401), falhas de rede e tratamento da resposta.

### Reais

Comandos para Linux e macOS, com um `anotacoes.txt` qualquer:

```bash
# sucesso (usa sua chave e consome saldo): mostra a lista
uv run main.py anotacoes.txt
# credencial ausente: "Chave de API ausente"
DEEPSEEK_API_KEY= uv run main.py anotacoes.txt
# credencial inválida: "Chave de API inválida"
DEEPSEEK_API_KEY=chave-falsa uv run main.py anotacoes.txt
# falha de comunicação: "Não consegui conectar ao DeepSeek"
HTTPS_PROXY=http://127.0.0.1:9 uv run main.py anotacoes.txt
```

## Limites e limitações conhecidas

- Só texto: não lê PDF, Word nem imagens.
- Todo o conteúdo informado é enviado ao DeepSeek. Não use dados pessoais ou sigilosos.
- O modelo pode errar prioridades e datas. Confira a lista antes de confiar nela.
- A resposta é limitada a 1000 tokens; listas muito longas são cortadas, com aviso.
- Não há nova tentativa automática quando o serviço falha.
- Testado apenas em Linux.
