# Devolutiva formativa — B4 da SA

**Estudante:** Guilherme  
**Turma:** Rio Negrinho — Tarde  
**Unidade Curricular:** Programação de Aplicativos  
**Projeto:** Controle de estoque  
**Atividade:** Banco de dados e operações CRUD  
**Referência da revisão:** 02/12/2026  
**Arquivo analisado:** `app.py`

## O que você já conseguiu desenvolver

Guilherme, o sistema de controle de estoque apresenta as quatro operações CRUD integradas ao SQLite.

A aplicação permite cadastrar produtos, consultar os registros, movimentar quantidades e excluir itens.

Entretanto, foi identificada uma inconsistência na criação da tabela de usuários que precisa ser corrigida antes da demonstração final.

Pontos positivos identificados:

- Criação da tabela `produtos`.
- Cadastro de produtos pela rota `/cadastrar`.
- Atualização das quantidades pela rota de movimentação.
- Exclusão de produtos por identificador.
- Utilização de consultas parametrizadas.
- Autenticação com hash de senhas.
- Substituição da chave de sessão fixa por configuração de ambiente ou geração aleatória.

## Comparação com a devolutiva anterior

### 1. Implementação do CRUD — ATENDIDO NO CÓDIGO

Os comandos INSERT, SELECT, UPDATE e DELETE estão disponíveis.

### 2. Configuração da sessão — EVOLUÇÃO IDENTIFICADA

A chave de sessão fixa mencionada anteriormente foi substituída.

### 3. Inicialização em banco limpo — PENDENTE

Existe uma divergência entre o nome da tabela criada e o nome utilizado pelas funções de autenticação.

## O que precisa ser corrigido

### 4. Corrigir o nome da tabela de usuários

Na função `conectar()`, o código utiliza:

    CREATE TABLE IF NOT EXISTS m

Entretanto, na função `login()`, a consulta utiliza:

    SELECT * FROM usuarios WHERE usuario = ?

A operação de cadastro também utiliza a tabela `usuarios`.

Isso significa que, ao executar o sistema com um banco novo, a tabela esperada pela autenticação poderá não existir.

**Como melhorar:** padronizar a criação da tabela para `usuarios` e revisar todas as referências.

Caso já existam dados cadastrados, não exclua a base sem realizar uma cópia. Planeje a migração dos registros.

### 5. Impedir estoque negativo

O controle de saída precisa considerar a quantidade disponível.

Exemplo:

- Estoque atual: 7 unidades.
- Solicitação de retirada: 8 unidades.

Nesse cenário, a operação deve ser rejeitada e o estoque precisa permanecer com 7 unidades.

Considere também utilizar uma restrição CHECK no banco.

### 6. Tratar produtos inexistentes

Uma movimentação ou exclusão pode receber um identificador inválido.

Verifique a existência do produto antes de informar que a operação foi concluída.

## Testes recomendados

| Teste | Resultado esperado |
|---|---|
| Iniciar com um banco de teste vazio | As tabelas são criadas corretamente |
| Cadastrar e autenticar usuário | O login funciona sem erro de tabela inexistente |
| Cadastrar produto com 10 unidades | O estoque apresenta 10 unidades |
| Retirar 3 unidades | O saldo passa para 7 |
| Tentar retirar 8 unidades | A operação é rejeitada |
| Reiniciar o sistema | Usuários e produtos permanecem registrados |

## Prioridades para a próxima versão

- [ ] Corrigir imediatamente o nome da tabela `usuarios`.
- [ ] Testar a inicialização em banco limpo.
- [ ] Conferir as validações de estoque.
- [ ] Tratar identificadores inexistentes.
- [ ] Demonstrar o fluxo completo de autenticação e CRUD.

## Mensagem final

Guilherme, o problema identificado é localizado, mas pode impedir o acesso ao sistema.

Corrija primeiro a inconsistência da tabela de usuários. Depois, demonstre o gerenciamento de estoque utilizando o fluxo normal da aplicação.

O CRUD está presente no código. A prioridade agora é garantir que ele possa ser utilizado sem depender de um banco previamente configurado.
