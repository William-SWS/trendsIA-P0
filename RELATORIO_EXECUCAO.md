# Relatório de execução: P0, primeiro fluxo com LLM

**Autor:** Samuel William Silva Almeida
**Repositório:** https://github.com/William-SWS/trendsIA-P0

## Problema e solução

Um estudante que anota recados de aulas e reuniões precisa transformar esse texto livre em tarefas com prioridade e prazo, porque essas informações se perdem no meio das anotações. A solução é um programa de terminal em Python que envia as anotações ao DeepSeek e mostra a lista organizada.

## Evolução por nível

- **Básico:** leitura das anotações pelo terminal ou por arquivo, chamada à API REST do DeepSeek, chave fora do código e dependências declaradas.
- **Intermediário:** uma função para cada responsabilidade, mensagens claras para os erros previsíveis, testes simulados, `.env.example`, README e integração por pull request.
- **Avançado:** parâmetros configuráveis por variáveis de ambiente, registro de execução sem dados sensíveis, mais testes e validação em ambiente limpo.

## Decisões principais

### 1. Chamar a API REST com `requests`

- **Alternativa considerada:** SDK `openai`.
- **Justificativa:** deixa a requisição e os códigos de erro (401, 402, 429, 503, timeout) visíveis no código.

### 2. Modelo `deepseek-flash` com raciocínio desligado

- **Alternativa considerada:** `deepseek-v4-pro` ou o modo de raciocínio ligado.
- **Justificativa:** a tarefa é simples e o Flash é mais barato. Com o raciocínio ligado, a `temperature` é ignorada.

### 3. Gerenciar o projeto com uv

- **Alternativa considerada:** `requirements.txt` com ambiente virtual manual.
- **Justificativa:** `uv run` prepara o ambiente e executa em um só comando, e o `uv.lock` trava as versões.

### 4. Um único `main.py` dividido em funções

- **Alternativa considerada:** pacote com vários módulos.
- **Justificativa:** o programa é pequeno; as funções já separam as responsabilidades.

### 5. Resposta em texto, com o formato pedido no prompt

- **Alternativa considerada:** exigir JSON e montar a lista no programa.
- **Justificativa:** o resultado é lido por uma pessoa. Em troca, o programa não confere se cada linha segue o formato.

## Testes e resultados

Executados em 06/12/2026, em Linux. "Real" usa a rede ou a API; "simulado" substitui a chamada.

| Teste | Entrada ou situação | Resultado esperado | Resultado obtido |
| --- | --- | --- | --- |
| Entrada válida (real) | 4 anotações fictícias | Lista com prioridade e prazo | 4 tarefas; "sexta" virou 11/12/2026 |
| Entrada vazia | Arquivo vazio | Envio impedido com orientação | "Entrada vazia, nada foi enviado" |
| Arquivo inexistente | Caminho errado | Mensagem clara | "Arquivo não encontrado" |
| Credencial ausente | Chave vazia | Aviso sem expor dados | "Chave de API ausente" |
| Credencial inválida (real) | Chave falsa | Encerramento controlado | HTTP 401, "Chave de API inválida" |
| Falha de comunicação (real) | Proxy inexistente | Mensagem compreensível | "Não consegui conectar ao modelo" |
| Timeout (real) | Limite de 0,001 s | Mensagem compreensível | "O modelo demorou demais para responder" |
| Configuração inválida | `DEEPSEEK_MAX_TOKENS=muito` | Execução recusada | "Configuração inválida" |
| Resposta cortada (real) | `DEEPSEEK_MAX_TOKENS=20` | Aviso ao usuário | Lista parcial seguida do aviso |
| Saldo, sobrecarga e formato inesperado (simulado) | Respostas falsas | Mensagem própria para cada caso | Testes passaram |
| Registro de execução | Log após os cenários | Sem chave, anotações ou caminhos | Nenhuma ocorrência |
| Testes sem chamada real | `uv run python -m unittest` | Todos passam | 9 de 9 |
| Ambiente limpo | Cópia dos arquivos, sem `.venv` e com cache vazio | Instala e executa pelo README | Instalou, testou e executou |

## Falhas e limitações

### Testes deixaram de ser encontrados

- **O que aconteceu:** depois de mover o teste para a pasta `tests/`, o comando do README passou a rodar zero testes.
- **Como foi identificado:** o comando respondeu `NO TESTS RAN`.
- **Como foi tratado:** foi criado o arquivo `tests/__init__.py`, e o mesmo comando voltou a encontrar os testes.

### Erro técnico extenso na primeira versão

- **O que aconteceu:** no nível Básico, uma chave inválida mostrava um *traceback*.
- **Como foi identificado:** em uma execução com chave falsa.
- **Como foi tratado:** no Intermediário, as falhas previstas passaram a gerar mensagens em português.

### Validação em ambiente limpo

A instalação não revelou erro no código. Sem nenhuma chave configurada, o programa avisa sobre a chave antes de olhar a entrada; por isso os cenários de entrada precisam de uma chave definida. O comportamento foi mantido para o usuário não colar um texto que não poderia ser enviado.

### Limitações que permanecem

- O modelo pode errar prioridades e datas, e o programa não verifica o conteúdo da lista.
- Quando o limite de tokens é atingido, a lista é cortada no meio de uma linha; há apenas um aviso.
- Não há nova tentativa automática, nem leitura de PDF ou Word.
- Testado somente em Linux, e a validação limpa usou uma cópia dos arquivos, não um clone do GitHub.

## Uso de IA no desenvolvimento

- **Ferramenta utilizada:** Claude Code (Anthropic).
- **Tarefa delegada:** propor o plano em três etapas, consultar a documentação da API do DeepSeek, escrever o código, os testes, o README e o rascunho deste relatório, e executar os cenários de teste.
- **Resultado aproveitado:** a estrutura do programa, o tratamento de erros, os testes e a documentação.
- **Correções ou alterações realizadas:** o autor pediu a migração para uv e a leitura por arquivo, moveu os testes para `tests/` e trocou parte das mensagens de "DeepSeek" para "o modelo". Os comandos Git ficaram a cargo do autor.
- **Forma de verificação:** testes automatizados, execuções reais com sucesso e falha e validação em ambiente limpo. Revisão do autor: **PREENCHER**.

## Reflexão final

- **Principal aprendizado:** **PREENCHER**
- **Competência mais desenvolvida:** **PREENCHER**
- **Aspecto a aprimorar:** **PREENCHER**

## Vídeo

https://youtu.be/p-NMpc7kqQQ
