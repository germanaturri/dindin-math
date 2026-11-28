# DinDin Math 💰

Sistema web de **gestão de finanças pessoais** desenvolvido por **Germana Turri** no Projeto Integrador
(Desenvolvimento de Sistemas) da UCEFF – Unidade Central de Educação FAEM Faculdade, polo Frederico Westphalen (RS). Permite lançar entradas e saídas, classificar gastos em categorias,
separar o que é fatura do cartão de crédito (inclusive compras parceladas), registrar a forma de
pagamento e visualizar gráficos comparativos e demonstrativos mensais.

## Funcionalidades

- Cadastro, login e logout com senha protegida por hash
- **Recuperação de senha** ("esqueci minha senha") com link enviado por e-mail, válido por 30 minutos e de uso único
- Categorias personalizáveis (entradas e saídas, com cor)
- Lançamentos com forma de pagamento (dinheiro, PIX, débito, crédito, boleto, transferência)
- Cartões de crédito com limite, dia de fechamento e de vencimento
- **Faturas automáticas**: cada compra no crédito vai para a fatura correta; compras parceladas
  geram uma parcela por fatura; faturas podem ser marcadas como pagas
- Extrato com filtros (mês, tipo, categoria, forma de pagamento, busca)
- **Dashboard** com indicadores e gráficos (gastos por categoria, entradas x saídas, formas de pagamento)
- **Relatórios** com demonstrativo mensal, evolução de 12 meses e exportação em CSV
- **Simulador de compra parcelada** (Tabela Price) que calcula os juros embutidos no parcelamento

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Plataforma | Web (responsiva) |
| Back-end | Python 3.10+ e Flask 3 (API REST em JSON) |
| Banco de dados | SQLite 3 (scripts DDL/DML em `database/`) |
| Front-end | HTML5, CSS3 e JavaScript puro (Fetch API); gráficos em SVG, sem bibliotecas externas |
| Testes | pytest (56 testes automatizados) e collection do Postman |
| Versionamento | Git e GitHub |

## Como executar

O DinDin Math roda **no próprio computador**: não precisa de hospedagem, de servidor de banco de
dados nem de servidor de e-mail. O banco SQLite é criado sozinho, já com dados de exemplo, na
primeira execução.

**Pré-requisito:** [Python 3.10 ou superior](https://www.python.org/downloads/). No Windows, marque
**"Add Python to PATH"** na primeira tela da instalação. Na primeira execução é preciso internet
para instalar o Flask (cerca de 1 minuto).

### Jeito mais fácil (atalho)

1. Baixe o repositório: botão verde **Code › Download ZIP** no GitHub e extraia o ZIP
   (ou `git clone https://github.com/germanaturri/dindin-math.git`).
2. Abra a pasta extraída e inicie:
   - **Windows:** dê dois cliques em **`iniciar_windows.bat`**
     (se aparecer "O Windows protegeu o computador", clique em *Mais informações › Executar assim mesmo*);
   - **Linux ou macOS:** no terminal, dentro da pasta, rode `bash iniciar_linux_mac.sh`.
3. O navegador abre sozinho em **http://127.0.0.1:5000**. Entre com a conta de demonstração:
   - **E-mail:** `demo@dindin.com`
   - **Senha:** `Demo1234`
4. Para encerrar, feche a janela preta (terminal) ou aperte `Ctrl+C`.

O atalho cria um ambiente virtual (`.venv`), instala as dependências de `requirements.txt` e roda o
`run.py`. Se a porta 5000 estiver ocupada, o sistema usa a próxima livre (5001, 5002...) e mostra o
endereço no terminal.

### Pelo terminal (manual)

```bash
cd dindin-math
python -m venv .venv
# Windows:        .venv\Scripts\activate
# Linux/macOS:    source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Opções: `python run.py --reset-db` recria o banco com os dados de exemplo;
`python run.py --sem-navegador` não abre o navegador.

### Testes automatizados

- **Windows:** dois cliques em `testar_windows.bat`
- **Linux/macOS:** `bash testar_linux_mac.sh`
- **Manual:** `python -m pytest -v` (com o ambiente ativado)

São 56 testes (cadastro, login, recuperação de senha, lançamentos, faturas, parcelamento,
relatórios, simulador e segurança).

### Testar a API no Postman

Com o sistema rodando, importe `docs/postman/DinDinMath.postman_collection.json`, execute a
requisição **Login (demo)** e depois rode a collection inteira pelo *Collection Runner*
(38 requisições com testes). Documentação dos endpoints: [`docs/API.md`](docs/API.md).

### Roteiro de teste manual

Passo a passo para conferir cada funcionalidade pelo navegador:
[`docs/ROTEIRO_DE_TESTE.md`](docs/ROTEIRO_DE_TESTE.md).

> **Recuperação de senha sem servidor de e-mail:** em "Esqueci minha senha", o link de redefinição
> aparece na própria tela (modo demonstração) e também no terminal. Para enviar e-mails de verdade,
> preencha as variáveis `DINDIN_SMTP_*` (veja abaixo).

## Configuração (parâmetros de conexão)

Nada precisa ser configurado para rodar. Opcionalmente, as variáveis de ambiente abaixo (modelo em `.env.example`) mudam o comportamento:

| Variável | Padrão | Descrição |
|---|---|---|
| `DINDIN_DB` | `instance/dindin.db` | Caminho do arquivo do banco SQLite |
| `DINDIN_SECRET_KEY` | gerada na 1ª execução (`instance/chave_secreta`) | Chave que assina o cookie de sessão; cada instalação tem a sua |
| `DINDIN_HOST` | `127.0.0.1` | Use `0.0.0.0` para acessar de outros computadores da rede |
| `DINDIN_PORTA` | `5000` | Porta do servidor |
| `DINDIN_SMTP_HOST`, `DINDIN_SMTP_PORTA`, `DINDIN_SMTP_USUARIO`, `DINDIN_SMTP_SENHA`, `DINDIN_SMTP_REMETENTE` | (vazio) | Servidor de e-mail para enviar o link de recuperação de senha (ex.: Gmail com "senha de app", porta 587) |
| `DINDIN_MOSTRAR_DEMO` | `1` | `0` esconde a dica da conta de demonstração na tela de login |
| `DINDIN_MODO_DEMO` | `1` sem SMTP | Em modo demonstração, o link de recuperação aparece na tela e no terminal |

> **Recuperação de senha sem servidor de e-mail:** em "Esqueci minha senha", o link aparece na própria tela
> (modo demonstração) e também no terminal onde o `python run.py` está rodando.

## Estrutura do projeto

```
dindin-math/
├── app/
│   ├── __init__.py          # fábrica da aplicação e rotas das páginas
│   ├── db.py                # conexão com o SQLite e criação do banco
│   ├── auth.py              # cadastro, login, logout, recuperação de senha, login_obrigatorio
│   ├── email_util.py        # envio de e-mail (SMTP) / modo demonstração
│   ├── validacao.py         # validação e conversão do payload (dinheiro, datas...)
│   ├── seguranca.py         # cabeçalhos HTTP, limite de tentativas (login e recuperação)
│   ├── erros.py             # erros padronizados em JSON
│   ├── api/                 # endpoints REST (categorias, cartões, lançamentos, faturas, relatórios, simulador)
│   ├── servicos/faturas.py  # regras do cartão: fatura de cada compra, divisão de parcelas
│   └── static/              # front-end: paginas/*.html, css/, js/
├── database/                # 01_ddl.sql, 02_dml.sql, 03_consultas_exemplo.sql
├── docs/                    # documentação, diagramas e entregas de cada etapa
│   ├── API.md
│   ├── ROTEIRO_DE_TESTE.md
│   ├── postman/
│   ├── entrega-01/ … entrega-04/
├── tests/                   # testes automatizados (pytest)
├── iniciar_windows.bat      # atalho: prepara o ambiente e inicia (Windows)
├── iniciar_linux_mac.sh     # atalho: prepara o ambiente e inicia (Linux/macOS)
├── testar_windows.bat       # atalho: roda os testes (Windows)
├── testar_linux_mac.sh      # atalho: roda os testes (Linux/macOS)
├── run.py                   # ponto de entrada
└── requirements.txt
```

## Entregas do Projeto Integrador

As pastas `docs/entrega-0N/` guardam só os PDFs de cada entrega. O código de cada item está no próprio repositório.

### Entrega 01 - Planejamento (`docs/entrega-01/`)

| Item | Onde está |
|---|---|
| Escopo, tecnologias, diagramas UML e MER, cronograma | `Entrega01_Diagramas_e_Cronograma.pdf` |
| Documento do projeto (ABNT), versão 1 | `Documento_Projeto_v1.pdf` |

### Entrega 02 - Funcionalidades básicas (`docs/entrega-02/`)

| Item | Onde está |
|---|---|
| Scripts DDL e DML e parâmetros de conexão | `database/01_ddl.sql`, `database/02_dml.sql`, `database/03_consultas_exemplo.sql`, `database/README.md`, `.env.example` |
| Wireframes das telas | `Documento_Projeto_v2.pdf` (seção de wireframes) |
| Implementação inicial das telas | `app/static/paginas/` |
| API / back-end | `app/` (Flask); documentação em `docs/API.md` |
| Collection do Postman | `docs/postman/DinDinMath.postman_collection.json` |
| Documento do projeto (ABNT), versão 2, e cronograma | `Documento_Projeto_v2.pdf`, `Cronograma.pdf` |

### Entrega 03 - Funcionalidades complementares (`docs/entrega-03/`)

| Item | Onde está |
|---|---|
| Passos 1, 2 e 4: revisão do planejamento, implementados x faltantes e plano de conclusão | `Balanco_Entrega03.pdf` |
| Passo 3: itens faltantes implementados | recuperação de senha (`app/auth.py`, `app/email_util.py`), faturas e parcelamento (`app/api/faturas.py`, `app/servicos/faturas.py`), dashboard, relatórios e CSV (`app/api/relatorios.py`), simulador (`app/api/simulador.py`), segurança (`app/seguranca.py`) |
| Qualidade técnica | testes em `tests/` e collection do Postman com 38 requisições |
| Documento do projeto (ABNT), versão 3, e cronograma | `Documento_Projeto_v3.pdf`, `Cronograma.pdf` |

### Entrega 04 - Entrega final (`docs/entrega-04/`)

| Item | Onde está |
|---|---|
| Aplicação funcional | todo o repositório (veja "Como executar"); roteiro de teste em `docs/ROTEIRO_DE_TESTE.md` |
| Documento de apresentação do projeto (ABNT), com prints de tela, MER e diagramas UML | `Documento_Projeto_Final.pdf` |
| Apresentação | `DinDinMath_Apresentacao.pdf` |
| Produção científica | `Resumo_Expandido_DinDinMath.pdf` (resumo expandido) e `Artigo_DinDinMath.pdf` (artigo completo) |
| Pitch (vídeo de 7 a 10 min) | roteiro em `Roteiro_Pitch_DinDinMath.pdf` |
| Cronograma final | `Cronograma.pdf` |
| Código-fonte documentado | `app/`, `tests/`, `README.md`, `docs/API.md` |
