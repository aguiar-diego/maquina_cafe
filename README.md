# API da máquina de café

API REST em FastAPI para cardápio, estoque, crédito, pedidos e manutenção. Os
dados operacionais são persistidos em MySQL; os valores monetários usam
`DECIMAL`/`Decimal` e as operações concorrentes usam transações InnoDB com
bloqueio de linhas.

## Configuração e execução

Configure o `.env` (não o adicione ao Git):

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=usuario_mysql
DB_PASSWORD=senha_mysql
DB_NAME=maquina_cafe
OPERATOR_USERNAME=operador
OPERATOR_PASSWORD=senha_forte
```

O arquivo `.env` já existente é carregado pelo `python-dotenv`; as credenciais
de operador devem ser definidas nele. Não são incluídas em respostas nem logs.
Na inicialização a API executa `database/init.sql`, que cria ou migra o esquema
de forma aditiva, sem apagar registros. Também é possível aplicar o script
manualmente com o cliente MySQL.

```bash
python -m pip install -r requirements.txt
uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Também é possível iniciar diretamente da pasta `src` com `python main.py`.

Swagger: `http://127.0.0.1:8000/docs`; verificação simples: `GET /status`.

## Rotas

| Método | Rota | Uso |
|---|---|---|
| `GET` | `/produtos` | Cardápio, preço e disponibilidade baseada nos insumos |
| `PUT` | `/operador/produtos/{produto_id}/preco` | Altera preço (`{"preco": 5.50}`) |
| `GET` | `/estoque` | Quantidade, unidade, capacidade e alerta dos insumos |
| `POST` | `/operador/estoque/{item_id}/reabastecer` | Reabastece em manutenção (`{"quantidade": 100}`) |
| `GET` | `/credito` | Saldo, limite, denominações e movimentos |
| `POST` | `/credito/moedas` | Insere denominação (`{"denominacao": 2.00}`) |
| `POST` | `/credito/devolver` | Devolve o saldo disponível |
| `POST` | `/pedidos` | Cria pedido (`{"produto_id": 1, "quantidade_acucar": 1}`) |
| `GET` | `/pedidos/{pedido_id}` | Consulta o pedido e reconcilia preparo vencido |
| `POST` | `/pedidos/{pedido_id}/cancelar` | Cancela pedido em preparo; não estorna estoque |
| `GET` | `/maquina` | Estado persistente atual |
| `POST` | `/operador/login` | Login (`{"usuario": "...", "senha": "..."}`) |
| `POST` | `/operador/manutencao/entrar` | Inicia manutenção |
| `POST` | `/operador/manutencao/sair` | Sai da manutenção |
| `POST` | `/operador/limpeza` | Registra limpeza durante manutenção |
| `GET` | `/operador/relatorio/vendas?inicio=AAAA-MM-DD&fim=AAAA-MM-DD` | Vendas concluídas no período |

As rotas `/operador/...` requerem `Authorization: Bearer <access_token>`. O
token é emitido pelo login e mantido em memória pelo processo da API. O saldo
máximo é R$ 50,00; são aceitos R$ 0,05, 0,10, 0,25, 0,50, 1, 2, 5 e 10.
Cada pedido consome os insumos cadastrados, 5 g por unidade de açúcar e um copo.
A conclusão ocorre ao consultar ou operar a máquina depois da previsão. Após
30 conclusões, a máquina aguarda limpeza.

## Testes

```bash
pytest
```
