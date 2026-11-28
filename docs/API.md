# Documentação da API REST - DinDin Math

- **Base URL (local):** `http://127.0.0.1:5000`
- **Formato:** JSON (`Content-Type: application/json`) em todas as requisições com corpo.
- **Autenticação:** sessão por cookie. Faça `POST /api/auth/login`; o navegador (ou o Postman)
  guarda o cookie `session` e o envia nas próximas requisições. Sem sessão, as rotas protegidas
  retornam **401**.
- **Valores monetários:** podem ser enviados como número (`18.5`) ou texto no formato brasileiro
  (`"1.234,56"`). Internamente são guardados em centavos. As respostas trazem `valor` (reais)
  e `valor_centavos`.
- **Collection do Postman:** `docs/postman/DinDinMath.postman_collection.json`
  (importe no Postman, rode "Login (demo)" e depois o Collection Runner).

## Códigos de resposta

| Código | Significado |
|---|---|
| 200 | Sucesso |
| 201 | Registro criado |
| 400 | Link de recuperação de senha inválido, expirado ou já usado |
| 401 | Não autenticado (faça login) ou credenciais inválidas |
| 404 | Registro não encontrado (ou pertence a outro usuário) |
| 409 | Conflito (e-mail já cadastrado, registro em uso, regra de negócio) |
| 415 | Corpo não enviado como JSON |
| 422 | Dados inválidos; o corpo traz `campos` com o erro de cada campo |
| 429 | Muitas tentativas de login ou de recuperação de senha (aguarde alguns minutos) |

Formato de erro:

```json
{ "erro": "Dados inválidos", "campos": { "valor": "Deve ser maior que zero", "data": "Data inválida (use AAAA-MM-DD)" } }
```

## 1. Autenticação

| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/auth/registrar` | Cria conta (`nome`, `email`, `senha` com 8+ caracteres, letras e números) e já inicia a sessão |
| POST | `/api/auth/login` | Inicia sessão (`email`, `senha`) |
| POST | `/api/auth/logout` | Encerra a sessão |
| GET | `/api/auth/me` | Dados do usuário logado |

Exemplo:

```http
POST /api/auth/login
Content-Type: application/json

{ "email": "demo@dindin.com", "senha": "Demo1234" }
```

```json
200 OK
{ "mensagem": "Login realizado", "usuario": { "id": 1, "nome": "Usuária Demonstração", "email": "demo@dindin.com" } }
```

<!-- E3 -->
### 1.1 Recuperação de senha (Entrega 03)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/auth/esqueci-senha` | Recebe `email` e envia o link de redefinição (token válido por 30 min). A resposta é sempre a mesma, exista ou não o e-mail |
| GET | `/api/auth/redefinir-senha/validar?token=` | Confere se o link ainda é válido e devolve o e-mail mascarado (`de***@dindin.com`) |
| POST | `/api/auth/redefinir-senha` | Recebe `token` e a nova `senha`; o link passa a ser inválido e as sessões antigas são encerradas |

- O token tem 256 bits aleatórios (`secrets.token_urlsafe`); no banco fica só o **hash SHA-256** (tabela `recuperacao_senha`).
- Um novo pedido invalida os links anteriores. Limite de 3 pedidos a cada 15 minutos por e-mail e IP (429).
- **Envio do e-mail:** configure `DINDIN_SMTP_HOST`, `DINDIN_SMTP_PORTA`, `DINDIN_SMTP_USUARIO`, `DINDIN_SMTP_SENHA`
  e `DINDIN_SMTP_REMETENTE`. Sem SMTP, o sistema fica em **modo demonstração**: o link aparece no terminal e
  no campo `link_demonstracao` da resposta (use `DINDIN_MODO_DEMO=0` em produção).

```json
POST /api/auth/esqueci-senha   { "email": "demo@dindin.com" }
200 OK
{ "mensagem": "Se o e-mail estiver cadastrado, você receberá um link para criar uma nova senha. O link vale 30 minutos.",
  "link_demonstracao": "http://127.0.0.1:5000/app/redefinir-senha?token=...", "aviso": "Modo demonstração ..." }
```
<!-- /E3 -->

## 2. Categorias

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/categorias?tipo=SAIDA` | Lista as categorias do usuário (filtro opcional por tipo) |
| GET | `/api/categorias/{id}` | Detalha uma categoria |
| POST | `/api/categorias` | Cria (`nome`, `tipo` ENTRADA/SAIDA, `cor` #RRGGBB) |
| PUT | `/api/categorias/{id}` | Altera (envie só os campos que mudam) |
| DELETE | `/api/categorias/{id}` | Exclui (bloqueado com 409 se houver lançamentos) |

## 3. Formas de pagamento

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/formas-pagamento` | Dinheiro, PIX, Débito, Crédito (`exige_cartao: true`), Boleto, Transferência |

## 4. Cartões de crédito

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/cartoes` | Lista cartões com `limite`, `usado` (faturas não pagas) e `disponivel` |
| GET | `/api/cartoes/{id}` | Detalha um cartão |
| POST | `/api/cartoes` | Cria (`nome`, `bandeira`, `limite`, `dia_fechamento` e `dia_vencimento` entre 1 e 28) |
| PUT | `/api/cartoes/{id}` | Altera (fechamento/vencimento só podem mudar se o cartão não tiver compras) |
| DELETE | `/api/cartoes/{id}` | Exclui (se tiver compras, desative com `"ativo": false`) |

## 5. Lançamentos

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/lancamentos` | Extrato com totais. Filtros: `mes` (AAAA-MM, padrão mês atual, ou `todos`), `tipo`, `categoria_id`, `forma` (código), `cartao_id`, `busca` |
| GET | `/api/lancamentos/{id}` | Detalha um lançamento |
| POST | `/api/lancamentos` | Registra entrada ou saída |
| PUT | `/api/lancamentos/{id}` | Altera um lançamento |
| DELETE | `/api/lancamentos/{id}` | Exclui (em compra parcelada, `?grupo=1` exclui todas as parcelas) |

Campos do POST: `tipo`, `descricao`, `valor`, `data` (AAAA-MM-DD), `categoria_id`,
`forma_pagamento_id`, `observacao` (opcional). Se a forma for **crédito**: `cartao_id` e
`parcelas` (1 a 48).

Exemplo de compra parcelada:

```http
POST /api/lancamentos
{ "tipo": "SAIDA", "descricao": "Fone de ouvido", "valor": "300,00", "data": "2026-11-12",
  "categoria_id": 10, "forma_pagamento_id": 4, "cartao_id": 1, "parcelas": 3 }
```

```json
201 Created
{ "mensagem": "Compra registrada em 3 parcelas",
  "lancamentos": [
    { "id": 92, "descricao": "Fone de ouvido (1/3)", "valor": 100.0, "data": "2026-11-12", "fatura_mes": "2026-12", "parcela_numero": 1, "parcela_total": 3 },
    { "id": 93, "descricao": "Fone de ouvido (2/3)", "valor": 100.0, "data": "2026-12-12", "fatura_mes": "2027-01", "parcela_numero": 2, "parcela_total": 3 },
    { "id": 94, "descricao": "Fone de ouvido (3/3)", "valor": 100.0, "data": "2027-01-12", "fatura_mes": "2027-02", "parcela_numero": 3, "parcela_total": 3 } ] }
```

**Regra da fatura:** compras antes do dia de fechamento entram na fatura que fecha naquele mês;
no dia do fechamento ou depois, vão para a seguinte. A fatura é identificada pelo mês do
vencimento. Parcelas caem uma por fatura. Na divisão, o resto dos centavos fica na 1ª parcela
(R$ 100,00 em 3x = 33,34 + 33,33 + 33,33).

<!-- E3 -->
## 6. Faturas (Entrega 03)

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/cartoes/{id}/faturas` | Faturas do cartão com total, quantidade e status (ABERTA, FECHADA, PAGA) |
| GET | `/api/faturas/{id}` | Fatura com a lista de lançamentos |
| POST | `/api/faturas/{id}/pagar` | Marca como paga (`data_pagamento` opcional, padrão hoje) |
| POST | `/api/faturas/{id}/reabrir` | Desfaz o pagamento |

## 7. Relatórios (Entrega 03)

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/relatorios/resumo?mes=` | Entradas, saídas, saldo, quanto foi no crédito, comparação com o mês anterior e faturas a vencer |
| GET | `/api/relatorios/por-categoria?mes=&tipo=SAIDA` | Total e percentual por categoria (gráfico de rosca) |
| GET | `/api/relatorios/por-forma-pagamento?mes=` | Total por forma de pagamento |
| GET | `/api/relatorios/evolucao?ate=AAAA-MM&meses=6` | Entradas x saídas mês a mês (gráfico de barras) |
| GET | `/api/relatorios/demonstrativo.csv?mes=` | Demonstrativo mensal em CSV (separador `;`, abre no Excel) |

## 8. Simulador (Entrega 03)

| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/simulador/parcelamento` | Calcula a parcela pela Tabela Price e compara com o preço à vista |

Corpo: `valor` (preço financiado), `parcelas`, `juros_mensal` (% ao mês) e `valor_a_vista`
(opcional). Fórmula: `PMT = PV · i / (1 − (1 + i)^−n)`. Quando um preço à vista é informado,
a API calcula também a taxa de juros embutida no parcelado (método da bisseção).
<!-- /E3 -->
