# Roteiro de teste do DinDin Math

Este passo a passo confere cada funcionalidade em cerca de 15 minutos. Antes de começar, inicie o
sistema (veja "Como executar" no `README.md`): dois cliques em `iniciar_windows.bat` no Windows, ou
`bash iniciar_linux_mac.sh` no Linux/macOS. O navegador abre em http://127.0.0.1:5000.

> Para voltar aos dados de exemplo originais a qualquer momento: feche o sistema, apague a pasta
> `instance` e inicie de novo (pelo terminal, `python run.py --reset-db` faz o mesmo).

## 1. Login e cadastro

| # | Faça | Resultado esperado |
|---|---|---|
| 1.1 | Entre com `demo@dindin.com` e a senha `Errada123` | Mensagem de e-mail ou senha incorretos |
| 1.2 | Erre a senha mais de 5 vezes seguidas | Depois da 5ª tentativa errada, o login fica bloqueado por 5 minutos (proteção contra tentativas) |
| 1.3 | Clique em **Criar conta** e cadastre um usuário novo com uma senha fraca, como `123` | O sistema recusa e explica a regra (mínimo de 8 caracteres, com letras e números) |
| 1.4 | Cadastre com uma senha válida | Entra no painel da conta nova, com categorias e formas de pagamento padrão |
| 1.5 | Clique em **Sair** e entre com `demo@dindin.com` / `Demo1234` | Abre o painel da conta de demonstração, já com dados |

## 2. Recuperação de senha

| # | Faça | Resultado esperado |
|---|---|---|
| 2.1 | Saia e, na tela de login, clique em **Esqueci minha senha** | Abre o formulário de recuperação |
| 2.2 | Informe `demo@dindin.com` | Aparece a mensagem de envio. Sem servidor de e-mail configurado, o link aparece na tela (modo demonstração) e no terminal |
| 2.3 | Abra o link e crie a nova senha `NovaSenha1` | Senha alterada; entre com ela |
| 2.4 | Abra o mesmo link de novo | Recusado: o link é de uso único (e também expira em 30 minutos) |

Depois do teste, para voltar à senha `Demo1234`, feche o sistema, apague a pasta `instance` e inicie de novo.

## 3. Categorias

| # | Faça | Resultado esperado |
|---|---|---|
| 3.1 | Menu **Categorias** › crie a categoria de saída "Academia" com uma cor | Aparece na lista de saídas |
| 3.2 | Edite o nome ou a cor | Alteração salva |

## 4. Lançamentos (entradas e saídas)

| # | Faça | Resultado esperado |
|---|---|---|
| 4.1 | Menu **Lançamentos** › **+ Novo lançamento**: entrada "Freela site", R$ 500,00, PIX | Aparece no extrato do mês e o saldo aumenta |
| 4.2 | Saída "Mensalidade", R$ 120,00, categoria Academia, cartão de débito | Aparece no extrato e o saldo diminui |
| 4.3 | Tente salvar com o valor `-3` ou sem descrição | O formulário mostra o erro em cada campo |
| 4.4 | Use os filtros (mês, tipo, categoria, forma de pagamento) e a busca | O extrato mostra só o que foi filtrado |

## 5. Cartão de crédito, fatura e parcelamento (regra principal)

O cartão **Nubank** de exemplo fecha no dia **3** e vence no dia **10**.

| # | Faça | Resultado esperado |
|---|---|---|
| 5.1 | Novo lançamento de saída: "Fone", R$ 300,00, data **28/11/2026**, forma **Cartão de crédito**, cartão Nubank, **3 parcelas** | São criadas 3 parcelas de R$ 100,00: "Fone (1/3)", "(2/3)" e "(3/3)" |
| 5.2 | Menu **Cartões** › faturas do Nubank | A parcela 1 está na fatura com vencimento em **dezembro/2026**, a 2 em **janeiro/2027** e a 3 em **fevereiro/2027** |
| 5.3 | Faça outra compra no Nubank com data **04/12/2026** (depois do fechamento) | Ela vai para a fatura de **janeiro/2027**, e não para a de dezembro |
| 5.4 | Faça uma compra de R$ 100,00 em 3 parcelas | Parcelas de R$ 33,34 + R$ 33,33 + R$ 33,33 (o centavo que sobra fica na 1ª) |
| 5.5 | Marque uma fatura como **paga** | A situação da fatura muda para paga |
| 5.6 | Exclua uma das parcelas do "Fone" | O sistema avisa que é uma compra parcelada e pergunta se exclui todas as parcelas ou só aquela |

## 6. Painel, relatórios e CSV

| # | Faça | Resultado esperado |
|---|---|---|
| 6.1 | Menu **Painel** | Saldo, entradas, saídas e fatura do mês, além dos gráficos por categoria, de entradas x saídas e por forma de pagamento |
| 6.2 | Menu **Relatórios** › use ‹ e › para trocar de mês | Demonstrativo mensal e evolução de 12 meses atualizados |
| 6.3 | Clique em **Exportar CSV** | Baixa um arquivo `.csv` que abre no Excel ou no LibreOffice |

## 7. Simulador de compra parcelada (Tabela Price)

| # | Faça | Resultado esperado |
|---|---|---|
| 7.1 | Menu **Simulador**: valor a financiar R$ 1.200,00, 10 parcelas, juros de 2,5% ao mês, preço à vista R$ 1.100,00 | Parcela de **R$ 137,11**, total de **R$ 1.371,11** e tabela de amortização |
| 7.2 | Veja a comparação com o preço à vista | Taxa embutida de cerca de **4,22% ao mês** e a indicação de que pagar à vista é mais vantajoso |

## 8. Celular e segurança

| # | Faça | Resultado esperado |
|---|---|---|
| 8.1 | No navegador, aperte F12 e ative o modo celular (ou diminua a janela) | O menu e as telas se reorganizam para a tela pequena |
| 8.2 | Saia e tente abrir http://127.0.0.1:5000/app/dashboard direto | Volta para a tela de login: as páginas exigem login |
| 8.3 | Entre com a conta criada no item 1.4 | Não aparece nenhum dado da conta de demonstração: cada usuário só vê os próprios dados |

## 9. Testes automatizados e API

| # | Faça | Resultado esperado |
|---|---|---|
| 9.1 | Dois cliques em `testar_windows.bat` (ou `bash testar_linux_mac.sh`) | **56 passed** |
| 9.2 | Com o sistema rodando, importe no Postman `docs/postman/DinDinMath.postman_collection.json`, rode **Login (demo)** e depois o *Collection Runner* | As 38 requisições passam nos testes |
