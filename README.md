# Agente de IA para Organização de Tarefas com Trello

Agente conversacional desenvolvido em Python com **Google Agent Development Kit (ADK)** e **Gemini**. Ele transforma uma conversa sobre as atividades do dia em cards de um quadro Trello.

O projeto foi organizado como um repositório independente, a partir da proposta apresentada no desafio da DIO e da referência `agents/agent04` do repositório [digitalinnovationone/agent-carbon-footprint](https://github.com/digitalinnovationone/agent-carbon-footprint/tree/main/agents/agent04).

## Funcionalidades

- Consulta a data atual e inicia a conversa perguntando quais são as tarefas do dia.
- Cria um card para cada tarefa, com nome, descrição e data de vencimento.
- Lista todos os cards ou filtra por status.
- Move cards entre **A fazer**, **Em andamento** e **Concluído**.
- Remove cards após confirmação explícita do usuário.

## Melhoria implementada

A melhoria principal é a **normalização dos status**. O agente reconhece variações com ou sem acentos e diferenças entre letras maiúsculas e minúsculas. Por exemplo, `concluído`, `concluido` e `CONCLUÍDO` são interpretados como o mesmo status.

Também foram incluídas melhorias complementares:

1. Ferramenta `remover_tarefa`, que estava descrita na instrução do projeto-base, mas não estava implementada nele.
2. Função única para criar a conexão com o Trello, evitando repetição de código.
3. Tratamento de erros nas ferramentas para informar problemas de configuração, quadro, lista ou comunicação.
4. Data de vencimento enviada em ISO 8601 ao meio-dia UTC, reduzindo o risco de o Trello exibir o dia anterior em fusos horários brasileiros atrás do UTC.
5. Testes automatizados para a normalização dos status e a conversão de datas.

## Tecnologias utilizadas

- Python 3.11 ou superior
- Google ADK (`google-adk`)
- Gemini (`gemini-3.5-flash` por padrão)
- Trello API por meio da biblioteca `py-trello`
- `python-dotenv` para carregar as credenciais do arquivo `.env`

> **Nota sobre a versão do Python:** o enunciado aceita Python 3.10 ou superior. A versão atual do `google-adk` utilizada neste projeto requer Python 3.11 ou superior; por isso, esta entrega define Python 3.11 como mínimo para manter compatibilidade com a dependência atual.

## Estrutura do projeto

```text
agente-ia-tarefas-trello/
├── agenttaskmanager/
│   ├── __init__.py
│   ├── agent.py
│   └── utils.py
├── tests/
│   ├── __init__.py
│   └── test_utils.py
├── .env.exemplo
├── .gitignore
├── README.md
└── requirements.txt
```

## 1. Configurar o Trello

1. Entre na sua conta do [Trello](https://trello.com/).
2. Crie um quadro para o agente. O nome padrão configurado é `DIO`, mas ele pode ser alterado pela variável `TRELLO_BOARD_NAME`.
3. Crie três listas no quadro: `A fazer`, `Em andamento` e `Concluído`.
4. Registre um aplicativo/Power-Up no [portal de Power-Ups do Trello](https://trello.com/power-ups/admin/) e obtenha a API Key e o API Secret.
5. Gere um token com permissões de leitura e escrita, conforme o [guia de configuração do Trello da DIO](https://github.com/digitalinnovationone/agent-carbon-footprint/blob/main/agents/agent04/readme.md).

Guarde a API Key, o API Secret e o token em local seguro. Não publique esses dados.

## 2. Obter a chave do Gemini

1. Acesse o [Google AI Studio](https://aistudio.google.com/).
2. Gere uma chave de API.
3. Guarde a chave para preencher o arquivo de configuração local.

## 3. Preparar o ambiente

É necessário ter Python 3.11 ou superior instalado.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.exemplo .env
```

### macOS / Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.exemplo .env
```

Abra o arquivo `.env` e substitua os valores de exemplo pelas suas credenciais reais:

- `GOOGLE_API_KEY`: chave obtida no Google AI Studio.
- `TRELLO_API_KEY`: API Key do Power-Up do Trello.
- `TRELLO_API_SECRET`: API Secret do Power-Up.
- `TRELLO_TOKEN`: token de autorização do Trello.
- `TRELLO_BOARD_NAME`: nome exato do quadro que o agente deve utilizar (padrão: `DIO`).
- `GEMINI_MODEL`: modelo Gemini utilizado pelo agente (padrão: `gemini-3.5-flash`).

**Atenção:** o arquivo `.env` está no `.gitignore`. Envie ao GitHub somente o `.env.exemplo`, nunca o arquivo `.env` preenchido.

## 4. Executar o agente

Com o ambiente virtual ativado e as credenciais configuradas, execute o comando abaixo na pasta raiz do projeto, isto é, na pasta que contém `agenttaskmanager/`:

```bash
adk web --port 8000
```

Abra `http://localhost:8000` no navegador e selecione o agente `agente_tarefas_trello`.

O ADK Web é uma interface de desenvolvimento e testes. Não é uma implantação de produção.

## 5. Testes automatizados

Os testes auxiliares não precisam de conta ou credenciais do Trello:

```bash
python -m unittest discover -s tests -v
```

Eles verificam a normalização dos status e a conversão de datas. Para comprovar a integração completa, configure suas credenciais e realize os testes práticos no `adk web`:

1. Informe uma ou mais tarefas do dia e confira a criação dos cards na lista `A fazer`.
2. Peça ao agente para listar todas as tarefas.
3. Peça para listar somente as tarefas `concluídas` e depois repita usando `concluido` sem acento.
4. Informe que uma tarefa está em andamento e confira a movimentação do card.
5. Informe que concluiu uma tarefa e confira se o card foi movido para `Concluído`.
6. Solicite a remoção de uma tarefa e confirme a exclusão quando o agente perguntar.

## 6. Evidências para o portfólio

Recomenda-se adicionar ao repositório capturas de tela próprias mostrando:

- A conversa no `adk web` com o cadastro de tarefas.
- Os cards criados no quadro Trello.
- A listagem com filtro por status.
- A movimentação de um card para `Em andamento` e `Concluído`.
- A confirmação da ferramenta de remoção, caso esse teste seja realizado.

As imagens devem ser capturadas após executar o projeto com suas próprias credenciais. Nenhuma captura fictícia foi incluída nesta entrega.

## Referências

- [Desafio DIO — repositório-base, pasta agent04](https://github.com/digitalinnovationone/agent-carbon-footprint/tree/main/agents/agent04)
- [Guia de configuração do Trello disponibilizado pela DIO](https://github.com/digitalinnovationone/agent-carbon-footprint/blob/main/agents/agent04/readme.md)
- [Documentação oficial — Google ADK para Python](https://google.github.io/adk-docs/)
- [Google AI Studio](https://aistudio.google.com/)
- [py-trello](https://github.com/sarumont/py-trello)

## Observação sobre a validação

O código e os testes auxiliares estão organizados para a entrega. A criação, listagem, movimentação e exclusão reais de cards dependem das credenciais da sua conta Google e do seu quadro Trello; essas operações precisam ser executadas no seu ambiente antes da submissão final.
