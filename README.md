# Documentação do Funcionamento do Código

## Inicialização em uma cópia recém-clonada

Esta seção descreve tudo o necessário para executar a API pela primeira vez em um ambiente novo.

### 1. Requisitos mínimos

Instale ou confirme:

- **Python 3.10 ou superior**. O código usa tipos modernos de Python, como `str | None`, e foi validado com Python 3.12.
- **MySQL 8.0 ou compatível**. O projeto usa `CREATE DATABASE`, migrations aditivas, `FOR UPDATE` e tabelas `InnoDB`.
- **pip** e **venv** para criar o ambiente Python isolado.
- Permissão de criação e alteração de banco no MySQL para o usuário configurado.
- Git para clonar o repositório.

No Linux, o Python e o pip precisam estar disponíveis no terminal:

```bash
python3 --version
python3 -m pip --version
```

O MySQL precisa estar em execução antes da inicialização da API. Confirme o acesso com:

```bash
mysql -u seu_usuario -p
```

### 2. Clonar o repositório

```bash
git clone <url-do-repositorio>
cd maquina_cafe
```

Substitua `<url-do-repositorio>` pela URL usada para obter o projeto.

### 3. Criar e ativar um ambiente virtual

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear o ambiente virtual, execute o PowerShell como usuário normal e habilite apenas a execução local com:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 4. Instalar as dependências

Na raiz do repositório, com o ambiente virtual ativo:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

O arquivo contém FastAPI, Uvicorn, Pydantic, python-dotenv, mysql-connector-python e as demais dependências da API.

### 5. Criar o usuário e o banco no MySQL

Entre no MySQL como administrador:

```bash
mysql -u root -p
```

Crie um usuário e conceda privilégios:

```sql
CREATE USER IF NOT EXISTS 'seu_usuario'@'localhost'
  IDENTIFIED BY 'sua_senha';

GRANT ALL PRIVILEGES ON maquina_cafe.* TO 'seu_usuario'@'localhost';
GRANT ALL PRIVILEGES ON maquina_cafe_teste.* TO 'seu_usuario'@'localhost';
FLUSH PRIVILEGES;
```

O banco `maquina_cafe` não precisa ser criado manualmente. `database/init.sql` executa `CREATE DATABASE IF NOT EXISTS maquina_cafe`.

O banco `maquina_cafe_teste` só é necessário para a suíte de testes; os testes criam e removem esse banco automaticamente.

Para executar os testes, o usuário também precisa de:

```sql
GRANT CREATE, DROP ON *.* TO 'seu_usuario'@'localhost';
FLUSH PRIVILEGES;
```

O MySQL pode exigir um modelo de senha compatível com o mysql-connector do Python. Em produção, use um usuário exclusivo da aplicação e privilégios mínimos necessários.

### 6. Criar o arquivo `.env`

Na raiz do repositório, crie um arquivo chamado `.env`:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=seu_usuario
DB_PASSWORD=senha_segura
DB_NAME=maquina_cafe
OPERATOR_USERNAME=operador
OPERATOR_PASSWORD=senha_do_operador
```

Campos:

- `DB_HOST`: endereço do servidor MySQL.
- `DB_PORT`: porta do servidor; o padrão é `3306`.
- `DB_USER`: usuário criado no MySQL.
- `DB_PASSWORD`: senha desse usuário.
- `DB_NAME`: banco usado pela aplicação. Deve ser `maquina_cafe`, salvo mudança deliberada no SQL e na configuração.
- `OPERATOR_USERNAME`: usuário utilizado em `POST /operador/login`.
- `OPERATOR_PASSWORD`: senha utilizada no mesmo login.


### 7. Iniciar a API

Da raiz do repositório:

```bash
python src/main.py
```

Esse modo usa o bloco `if __name__ == "__main__"` e inicia Uvicorn em `127.0.0.1:8000` com reload ativo.

Outra opção recomendada para desenvolvimento é:

```bash
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
```

Outra opção para produção local, sem reload:

```bash
python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Ao iniciar, o lifespan:

1. cria o pool com cinco conexões MySQL;
2. conecta no banco configurado;
3. executa `database/init.sql`;
4. cria ou migra as tabelas aditivamente;
5. insere a máquina e os dados iniciais quando ainda não existem;
6. mantém a API ativa.

Se o banco estiver indisponível ou as credenciais estiverem incorretas, a inicialização falhará antes de aceitar requisições.

### 8. Conferir a inicialização

A documentação interativa estará em:

- Swagger: `http://127.0.0.1:8000/docs`
- OpenAPI: `http://127.0.0.1:8000/openapi.json`

Verifique o status da máquina:

```bash
curl http://127.0.0.1:8000/status
```

Resposta esperada:

```json
{
  "id": 1,
  "credito": "0.00",
  "estado": "PRONTA",
  "preparos_desde_limpeza": 0
}
```

### 9. Executar os testes

Com o MySQL ativo e o usuário configurado:

```bash
pytest -q
```

A suíte recria o banco isolado `maquina_cafe_teste`. Ela não deve usar o banco configurado em `DB_NAME` como banco real.

### 10. Configurar o interpretador no VS Code/Pylance

No VS Code:

1. abra a pasta raiz do repositório;
2. execute `Python: Select Interpreter`;
3. selecione `.venv/bin/python` no Linux/macOS ou `.venv\Scripts\python.exe` no Windows.
4. abra novamente um arquivo Python e confirme a lista de imports.

Isso evita diagnósticos como `Import "fastapi" could not be resolved` quando o Pylance está conectado ao Python do sistema em vez do ambiente virtual.

## Visão geral

O projeto é uma API REST feita em FastAPI para operar uma máquina de café. Os dados são persistidos em MySQL e organizados em quatro camadas principais:

1. API e inicialização.
2. Endpoints HTTP e conversão de erros.
3. Regras de negócio e estados.
4. Persistência e repositórios SQL.

A aplicação não instancia objetos ORM. Cada requisição cria um `CafeService`, que usa o pool de conexões configurado em `src/main.py` e delega operações SQL a repositórios.

## Estrutura de pastas

```text
src/
  main.py                     Inicialização da API e lifespan
  config.py                   Carrega .env e configurações
  endpoints/
    endpoints.py              Rotas, schemas Pydantic e handlers HTTP
  negocio/
    erros/                    Exceções sem dependência do HTTP
    estados/                  State pattern da máquina
    modelos/                  Dataclasses e enum de domínio
    servicos/                 Orquestração das regras de negócio
  persistencia/
    conexao.py                Pool e context manager de transação
    repositorios/             Operações SQL por agregado

database/
  init.sql                    Criação e migração aditiva do banco

tests/
  conftest.py                 Fixture pytest
  suporte.py                  Infraestrutura, cliente HTTP e SQL
  test_*.py                   Testes de caixa-preta da API
```

Os diretórios `negocio` e `persistencia` são organizados por responsabilidade, enquanto os repositórios isolam strings SQL do restante da aplicação.

## Inicialização da API

A inicialização começa em `src/main.py`.

### 1. Imports e configuração

`src/config.py` carrega o arquivo `.env` situado na raiz do projeto e monta:

- `DB_CONFIG`, usado pelo pool MySQL;
- `OPERATOR_USERNAME`;
- `OPERATOR_PASSWORD`.

### 2. Pool e banco

O lifespan assíncrono do FastAPI:

1. chama `criar_pool()`;
2. guarda o pool em `app.state.db_pool`;
3. chama `inicializar_banco(app.state.db_pool)`;
4. executa o conteúdo de `database/init.sql`;
5. mantém a API ativa até o encerramento do lifespan.

O pool é criado por `MySQLConnectionPool` com cinco conexões e nome `maquina_cafe_pool`.

`inicializar_banco()` lê o `init.sql`, divide os comandos por `;` e executa cada comando em uma conexão. As alterações são comitadas em sucesso e desfeitas em caso de exceção.

### 3. Instâncias criadas

Na inicialização da API não é criado um `CafeService` global. São criados:

- uma instância `FastAPI`;
- um router contendo as rotas;
- um pool MySQL;
- o estado de aplicação `app.state.db_pool`;
- opcionalmente, `app.state.operator_token` no primeiro login bem-sucedido.

Cada requisição chama `obter_service(request)`, que cria uma nova instância de `CafeService` com o pool atual.

### 4. Middleware, routers e handlers

`main.py` inclui o `router` de `src/endpoints/endpoints.py` e registra handlers para:

- `ValueError`;
- `RequestValidationError`;
- `ErroNegocio`.

Os handlers usam respostas JSON padronizadas e mantêm HTTP fora da camada de regras de negócio.

## Fluxo de uma requisição

O fluxo típico é:

```text
HTTP
  -> endpoint do APIRouter
  -> obter_service(request)
  -> CafeService
  -> repositório
  -> transação MySQL
  -> resposta SQL/JSON
```

Por exemplo, ao inserir crédito:

1. o endpoint valida `CreditoRequest`;
2. `obter_service(request)` cria `CafeService`;
3. `adicionar_credito()` valida a denominação;
4. `transacao(pool)` pega uma conexão;
5. `MaquinaRepository` bloqueia e lê a máquina;
6. o crédito e o movimento são atualizados;
7. a transação confirma as duas alterações juntas.

Qualquer exceção dentro da transação executa rollback.

## Endpoints

`src/endpoints/endpoints.py` usa FastAPI/APIRouter e Pydantic.

Os modelos de entrada são:

- `CreditoRequest`: denominação maior que zero;
- `PrecoRequest`: preço maior que zero;
- `PedidoRequest`: produto positivo e açúcar entre zero e três;
- `ReabastecimentoRequest`: quantidade positiva;
- `LoginRequest`: usuário e senha como strings.

Os endpoints públicos lidam com cardápio, estoque, crédito, pedidos e consulta da máquina.

Os endpoints `/operador/...` usam `Depends(operador_autenticado)`, exceto o próprio login. Esse dependency exige `Authorization: Bearer <token>`.

### Rotas oficiais

| Método | Rota | Finalidade |
|---|---|---|
| `GET` | `/status` | Consulta o estado persistido da máquina |
| `GET` | `/produtos` | Lista cardápio, preços e disponibilidade |
| `PUT` | `/operador/produtos/{produto_id}/preco` | Altera o preço de um produto |
| `GET` | `/estoque` | Lista estoque público |
| `GET` | `/operador/estoque` | Lista estoque para operador |
| `POST` | `/operador/estoque/{item_id}/reabastecer` | Reabastece um reservatório em manutenção |
| `GET` | `/credito` | Consulta saldo, limite e movimentos |
| `POST` | `/credito` | Insere uma denominação aceita |
| `POST` | `/credito/devolver` | Devolve todo o crédito disponível |
| `POST` | `/pedidos` | Cria um pedido |
| `GET` | `/pedidos` | Lista pedidos |
| `GET` | `/pedidos/{pedido_id}` | Consulta um pedido |
| `POST` | `/pedidos/{pedido_id}/cancelar` | Cancela um pedido em preparo |
| `GET` | `/maquina` | Consulta o estado da máquina |
| `POST` | `/operador/login` | Obtém o token do operador |
| `POST` | `/operador/manutencao/entrar` | Entra em manutenção |
| `POST` | `/operador/manutencao/sair` | Sai da manutenção |
| `POST` | `/operador/limpeza` | Registra limpeza |
| `POST` | `/operador/manutencao/limpeza` | Alias legado da limpeza |
| `GET` | `/operador/relatorio` | Relatório de vendas concluídas |

Denominações aceitas em `POST /credito`:

```text
R$ 0,50
R$ 1,00
R$ 2,00
R$ 5,00
R$ 10,00
R$ 20,00
```

O relatório usa parâmetros `inicio` e `fim` no formato `AAAA-MM-DD`.

Os handlers mapeiam exceções de domínio para HTTP:

- `404`: recurso não encontrado;
- `402`: crédito insuficiente;
- `409`: ocupação, cancelamento inválido, estoque insuficiente, transição inválida;
- `422`: capacidade excedida;
- `503`: manutenção ou espera de limpeza;
- `400`: `ValueError` ou erro de validação Pydantic.

## Relacionamento das classes

### `CafeService`

É o principal orquestrador em `src/negocio/servicos/servicos.py`. Não contém o SQL diretamente.

Durante a construção, instancia:

- `CardapioRepository`;
- `EstoqueRepository`;
- `MaquinaRepository`;
- `PedidosRepository`;
- `CreditoRepository`.

Também mantém o pool MySQL recebido pelo construtor.

`CafeService` usa os repositórios para:

- validar estado;
- consultar ou alterar produtos;
- consultar ou alterar estoque;
- alterar crédito;
- criar, cancelar e concluir pedidos;
- gerar relatório;
- entrar/sair de manutenção;
- registrar limpeza.

### Repositórios

Cada repositório trabalha com uma conexão já obtida pela transação:

- `CardapioRepository`: cardápio e preço;
- `EstoqueRepository`: quantidade, capacidade, níveis e alerta;
- `MaquinaRepository`: estado, créditos e preparos;
- `PedidosRepository`: criação, consulta, cancelamento, conclusão e relatório;
- `CreditoRepository`: histórico de movimentos.

Os repositórios não recebem o pool e não decidem regras de negócio. O serviço decide a sequência e os repositórios executam SQL.

### Estados da máquina

O State Pattern está em `src/negocio/estados`.

`EstadoMaquina` é a classe base e declara as operações permitidas ou rejeitadas.

Estados concretos:

- `Pronta`: aceita pedidos e pode entrar em manutenção;
- `Preparando`: rejeita novo pedido, permite cancelamento e impede manutenção;
- `AguardandoLimpeza`: rejeita pedidos e permite entrar em manutenção;
- `Manutencao`: rejeita pedidos, permite reabastecimento e limpeza.

`CafeService._estado()` recebe o nome persistido no banco e instancia o estado correspondente. `_reconciliar()` decide se um pedido vencido deve concluir e alterar o estado persistido.

### Exceções de negócio

As classes em `src/negocio/erros/excecoes.py` representam falhas sem conhecer FastAPI ou status HTTP.

`ErroNegocio` centraliza:

- `codigo`;
- `mensagem`;
- exceção Python.

O endpoint transforma o objeto em JSON por meio de `tratar_erro_negocio()`.

### Modelos

Os dataclasses estão em `src/negocio/modelos`:

- `Bebida`;
- `ItemEstoque`;
- `Maquina`;
- `Pedido`;
- `StatusPedido`.

Atualmente o fluxo principal usa principalmente dicionários vindos dos repositórios. Esses dataclasses representam tipos de domínio disponíveis, mas não são usados pelo fluxo HTTP/SQL atual.

## Persistência e transações

`src/persistencia/conexao.py` fornece o context manager `transacao(pool)`.

Cada operação de `CafeService` usa uma transação para tornar o conjunto de operações consistente. O padrão é:

```python
with transacao(self.pool) as conexao:
    # ler com FOR UPDATE quando necessário
    # alterar repositórios
    # confirmar ou lançar exceção
```

Em caso de sucesso, `transacao` chama `commit()`. Em caso de exceção, chama `rollback()`. Depois, fecha a conexão e a devolve ao pool.

Operações críticas usam `FOR UPDATE`, como consulta da máquina, cardápio, estoque e pedido em preparo.

## Banco de dados

`database/init.sql` cria ou migra:

- `cardapio`;
- `estoque`;
- `maquina`;
- `pedidos`;
- `movimentos_credito`.

Ele também cria a máquina principal com `id = 1`, insere os seis insumos iniciais e insere as cinco bebidas padrão.

O script é aditivo:

- `CREATE TABLE IF NOT EXISTS` preserva estruturas existentes;
- `INSERT IGNORE` evita sobrescrever registros existentes;
- blocos dinâmicos adicionam colunas ausentes;
- índices existentes são testados antes da criação;
- atualizações específicas corrigem seeds legados sem substituir consumo real.

## Estados e ciclo de preparo

O fluxo normal é:

```text
PRONTA
  -> pedido criado
  -> estoque debitado
  -> crédito debitado
  -> pedido EM_PREPARO
  -> máquina PREPARANDO
```

Sempre que uma operação chama `_reconciliar()`:

1. a máquina é lida com bloqueio;
2. se não estiver `PREPARANDO`, nada é reconciliado;
3. se estiver `PREPARANDO`, é procurado o pedido mais recente `EM_PREPARO`;
4. se não houver pedido em preparo, a máquina volta a `PRONTA`;
5. se o término previsto ainda não chegou, a máquina continua preparando;
6. se o término chegou, o pedido passa a `CONCLUIDO`;
7. o contador de preparos aumenta;
8. após 30 preparos concluídos, o estado muda para `AGUARDANDO_LIMPEZA`.

Esse mecanismo permite concluir o pedido durante a próxima operação da API, sem tarefa agendada ou worker em segundo plano.

## Fluxos principais

### Inserção e devolução de crédito

O serviço aceita apenas denominações fixas e limita o saldo em `R$ 50,00` na inserção.

Cada inserção gera um movimento `INSERCAO`. A devolução zera o crédito e gera um movimento `DEVOLUCAO`, quando houver saldo.

### Criação de pedido

O pedido exige:

- máquina pronta;
- produto existente;
- estoque suficiente;
- crédito suficiente.

Os requisitos são água, café, leite, chocolate, açúcar e um copo. Para cada insumo, a unidade consumida é expressa em `produto` ou em `acucar * 5`.

Se todas as verificações passarem, a transação:

1. debitada o estoque;
2. debita o crédito;
3. registra pagamento;
4. cria o pedido;
5. muda a máquina para `PREPARANDO`.

### Cancelamento

Somente um pedido `EM_PREPARO` pode ser cancelado. O cancelamento:

- muda o pedido para `CANCELADO`;
- devolve integralmente o preço ao crédito;
- registra `DEVOLUCAO_PEDIDO`;
- muda a máquina para `PRONTA`.

O estoque não é restocado pelo cancelamento.

### Manutenção e limpeza

Somente a máquina pronta ou aguardando limpeza pode entrar em manutenção.

Durante manutenção é permitido:

- reabastecer estoque;
- registrar limpeza.

O reabastecimento respeita `capacidade_maxima`. Ao sair da manutenção:

- volta a `PRONTA` se não houver limpeza pendente;
- volta a `AGUARDANDO_LIMPEZA` se o contador ainda estiver em pelo menos 30.

Registrar limpeza zera o contador e mantém o estado em manutenção até a saída.

### Relatório

O relatório consulta pedidos com status `CONCLUIDO` em um intervalo inclusivo de início e exclusivo no dia seguinte ao fim. Retorna:

- data inicial;
- data final;
- quantidade total;
- receita total;
- agregação por bebida.
