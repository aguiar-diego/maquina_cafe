# Documentação Detalhada dos Testes

Data: 2026-12-10

## 1. Objetivo da suíte

Esta suíte valida o comportamento externo da API da máquina de café. Os testes são organizados como testes de caixa-preta:

- enviam requisições HTTP com `FastAPI.testclient.TestClient`;
- verificam códigos de status e corpos JSON;
- consultam o banco somente para preparar, reiniciar ou avançar estados;
- não chamam diretamente `CafeService` nem repositórios;
- reproduzem regras de negócio declaradas por RN01 até RN12;
- verificam persistência após reinício da API;
- simulam o avanço do tempo sem esperar em tempo real.

Não foi substituído o banco por mocks do MySQL. Os testes criam um banco real isolado chamado `maquina_cafe_teste`, executam o lifespan da aplicação e usam transações reais do mysql-connector.

## 2. Resultado consolidado

Resultado da execução completa mais recente:

```text
231 passed
1 warning
```

Não houve testes com falha.

O resultado foi obtido com:

```bash
pytest -q
```

O tempo da execução foi aproximadamente 107 segundos.

Há um único aviso de depreciação:

```text
StarletteDeprecationWarning:
Using `httpx` with `starlette.testclient` is deprecated
```

Esse aviso vem da integração entre a versão atual de Starlette/TestClient e httpx. Ele não causou falha e não representa falha de uma regra de negócio.

## 3. Quantidade de casos coletados

`pytest --collect-only -q` coletou **231 casos executáveis**.

| Arquivo | Casos coletados | Área principal |
|---|---:|---|
| `tests/test_01_cardapio_status_estoque_inicial.py` | 12 | estado inicial, cardápio e reservatórios |
| `tests/test_02_credito_troco.py` | 29 | RN01 crédito e RN06 troco |
| `tests/test_03_pedidos.py` | 65 | RN02, RN03 e RN04; consumo e preparo |
| `tests/test_04_cancelamento.py` | 10 | RN05 cancelamento |
| `tests/test_05_limpeza_manutencao.py` | 20 | RN07 limpeza e RN08 manutenção |
| `tests/test_06_operador_auth_estoque.py` | 60 | RN09 reabastecimento e RN11 autenticação |
| `tests/test_07_preco_relatorio.py` | 26 | RN10 preço e RN12 relatório |
| `tests/test_08_persistencia.py` | 9 | persistência após reinício |
| **Total** | **231** | |

A diferença entre funções de teste e casos coletados ocorre por parametrização. Por exemplo, cinco bebidas parametrizadas geram cinco casos a partir de uma única função.

## 4. Configuração do pytest

O arquivo `pytest.ini` contém:

```ini
[pytest]
testpaths = tests
pythonpath = tests
addopts = -ra
filterwarnings =
    ignore::DeprecationWarning
```

Significado:

- `testpaths = tests`: o pytest procura testes no diretório `tests`;
- `pythonpath = tests`: permite os imports `import suporte` e `from suporte import ...`;
- `addopts = -ra`: exibe um resumo das provas ignoradas ou com outros resultados especiais;
- avisos de depreciação são filtrados na configuração.

Mesmo com o filtro de depreciação, o aviso do Starlette/TestClient aparece porque ele é emitido em uma posição ainda mostrada pela execução.

## 5. Fixture principal

O arquivo `tests/conftest.py` cria a fixture `m`:

```python
@pytest.fixture
def m():
    maquina = Maquina(APP)
    yield maquina
    maquina.fechar()
```

Cada teste recebe uma máquina nova.

O ciclo é:

1. recriar `maquina_cafe_teste`;
2. abrir o `TestClient`;
3. disparar o lifespan da aplicação;
4. criar o pool;
5. inicializar o banco pela função alternativa dos testes;
6. executar o teste;
7. fechar o `TestClient`;
8. remover as conexões do pool.

Isso isola o estado da máquina, crédito, estoque, pedidos e movimentos para cada caso.

## 6. Infraestrutura de teste

### 6.1. `tests/suporte.py`

`tests/suporte.py` contém a infraestrutura compartilhada e a fachada HTTP.

Suas funções principais são:

- localizar `src/main.py`;
- carregar as constantes da especificação;
- configurar o banco isolado;
- importar a aplicação;
- interceptar a inicialização do banco;
- recriar o banco de teste;
- executar SQL administrativo;
- encapsular chamadas HTTP;
- verificar estados, estoque, crédito e relatórios;
- centralizar mensagens de erro.

### 6.2. Seleção da pasta da aplicação

`suporte.py` procura uma pasta contendo `main.py`. Por padrão, tenta:

```text
backend
src
app
raiz do repositório
```

A variável de ambiente `APP_DIR` pode apontar diretamente para outra pasta.

### 6.3. Proteção do banco real

Antes dos testes, `preparar_ambiente()` salva o nome do banco real e substitui `DB_CONFIG["database"]` por `maquina_cafe_teste`.

A função `_checar_init_sql()` verifica se `database/init.sql` contém referência qualificada ao banco real. Essa proteção impede que o script execute algo como `maquina_cafe.pedidos` durante os testes.

Em seguida, `persistencia.conexao.inicializar_banco` é substituído por `_inicializar_banco_de_teste` antes da importação de `main`.

### 6.4. Inicialização do banco de teste

O inicializador de teste:

- abre uma conexão sem especificar o banco real;
- cria `maquina_cafe_teste`;
- ignora os comandos `CREATE DATABASE`, `DROP DATABASE`, `USE` e similares;
- executa o restante de `database/init.sql`;
- faz commit em sucesso;
- faz rollback em erro.

Isso permite que o mesmo `init.sql` seja testado sem apagar o banco de produção.

### 6.5. Classe `Maquina`

A classe `Maquina` é uma fachada do sistema para os testes.

Ela fornece métodos de alto nível como:

- `produtos()`;
- `status()`;
- `estado()`;
- `saldo()`;
- `preparos()`;
- `inserir()`;
- `pedir()`;
- `pedido()`;
- `cancelar()`;
- `troco()`;
- `comprar()`;
- `estoque()`;
- `entrar_manutencao()`;
- `sair_manutencao()`;
- `limpar()`;
- `reabastecer()`;
- `definir_preco()`;
- `relatorio()`;
- `reiniciar()`.

Essa fachada reduz repetição sem testar diretamente os objetos internos.

### 6.6. Métodos HTTP brutos

`Maquina.get()`, `Maquina.post()` e `Maquina.put()` enviam requisições pelo TestClient.

O atributo `auth` suporta:

- `False`: sem token;
- `True`: usar o token obtido por login;
- `str`: enviar o cabeçalho Authorization exatamente informado.

Os métodos transformam a resposta em `Resp(status, corpo)`.

### 6.7. Simulação do tempo

Os testes não usam `time.sleep()`.

O método `esperar(segundos)` executa SQL que:

- desloca `data_hora`;
- desloca `previsao_termino`;
- desloca `data_conclusao` quando ela existe.

Essa técnica faz o MySQL considerar que os pedidos nasceram ou deveriam terminar no passado.

O método `recuar_dias(dias)` chama `esperar(dias * 86400)`.

Isso permite testar relatórios por dias sem aguardar relógio real.

## 7. Testes iniciais: cardápio e estado

Arquivo:

```text
tests/test_01_cardapio_status_estoque_inicial.py
```

Casos coletados: **12**.

Cobertura:

- existem exatamente cinco bebidas;
- os preços iniciais estão corretos;
- os tempos de preparo estão corretos;
- todas as bebidas começam disponíveis;
- `/produtos` é público;
- `/status` é público;
- a máquina começa `PRONTA`;
- o crédito inicial é zero;
- o contador de preparos começa em zero;
- todos os reservatórios começam cheios;
- nenhum reservatório começa com alerta;
- os limites de alerta estão coerentes.

As bebidas são parametrizadas por seus IDs, gerando um caso separado para cada ID.

## 8. Crédito e troco

Arquivo:

```text
tests/test_02_credito_troco.py
```

Casos coletados: **29**.

### RN01: inserção de crédito

A suíte testa:

- denominações válidas;
- acumulação de crédito;
- rejeição de moedas/cédulas inválidas;
- corpo Pydantic malformado;
- limite exato de R$ 50;
- recusa acima de R$ 50;
- manutenção do saldo após tentativa inválida;
- limites por valores que estouram R$ 50 por pouco.

Denominações aceitas:

```text
R$ 0,50
R$ 1,00
R$ 2,00
R$ 5,00
R$ 10,00
R$ 20,00
```

### RN06: devolução

A suíte testa:

- devolução integral do saldo;
- decomposição entre saldo de pedido e troco;
- troco durante preparo;
- saldo inexistente;
- troco com crédito zero;
- inexistência de crédito após devolução.

## 9. Pedidos, consumo e preparo

Arquivo:

```text
tests/test_03_pedidos.py
```

Casos coletados: **65**.

Esta é a maior área da suíte.

### RN02: aceite do pedido

São testados:

- crédito exatamente igual ao preço;
- crédito abaixo do preço;
- crédito insuficiente sem débito;
- estoque insuficiente sem débito;
- máquina ocupada sem segundo pedido;
- açúcar fora dos limites;
- produto inexistente;
- produto com ID inválido;
- corpo JSON malformado;
- último copo;
- limite exato de açúcar;
- diferenças entre bebidas que usam leite.

Os testes também verificam que recusas não alteram crédito, estoque ou estado da máquina.

### RN03: cobrança e consumo

Cobertura por cada combinação de:

- cinco bebidas;
- quatro níveis de açúcar.

São confirmados:

- preço cobrado;
- sobra de crédito;
- consumo de água;
- consumo de café;
- consumo de leite;
- consumo de chocolate;
- consumo de açúcar;
- consumo de um copo;
- ausência de açúcar quando a quantidade padrão é omitida.

O açúcar usa cinco gramas por unidade.

### RN04: preparo

São testados:

- criação em `EM_PREPARO`;
- máquina em `PREPARANDO`;
- diferença exata entre início e previsão;
- tempo específico de cada bebida;
- conclusão antes/depois da previsão;
- consulta ou operação que reconciliam o estado;
- volta automática a `PRONTA`;
- criação sequencial de pedidos;
- IDs sequenciais.

### Estoque específico

Há testes separados para:

- 50 copos;
- o último copo;
- estoque de açúcar exato;
- estoque de açúcar insuficiente;
- leite insuficiente;
- bebidas dependentes ou independentes de leite;
- reabastecimento que torna bebidas disponíveis novamente.

## 10. Cancelamento

Arquivo:

```text
tests/test_04_cancelamento.py
```

Casos coletados: **10**.

RN05 cobre:

- cancelamento de pedido em preparo;
- devolução integral do preço;
- manutenção do estoque consumido;
- volta imediata a `PRONTA`;
- pedido cancelado permanecendo cancelado;
- cancelamento de pedido concluído;
- dupla tentativa de cancelamento;
- pedido inexistente;
- pedido cancelado não contando como preparo concluído;
- estorno que pode fazer o crédito ultrapassar R$ 50.

No último cenário, o limite máximo é tratado como válido somente para novas inserções. O estorno integral é mantido sem subtração.

## 11. Limpeza e manutenção

Arquivo:

```text
tests/test_05_limpeza_manutencao.py
```

Casos coletados: **20**.

### RN07: limpeza obrigatória

Testam-se:

- 29 preparos deixam a máquina pronta;
- 30 preparos a deixam aguardando limpeza;
- o 30º só dispara após a conclusão;
- pedidos bloqueados em `AGUARDANDO_LIMPEZA`;
- crédito ainda pode ser inserido nesse estado;
- troco ainda pode ser solicitado;
- limpeza fora da manutenção é inválida;
- limpeza zera o contador;
- novos 30 preparos são necessários para novo bloqueio.

### RN08: manutenção

Testam-se:

- entrada a partir de `PRONTA`;
- entrada a partir de `AGUARDANDO_LIMPEZA`;
- bloqueio durante `PREPARANDO`;
- bloqueio ao tentar entrar repetidamente;
- saída para `PRONTA`;
- saída fora da manutenção;
- saída sem limpeza a partir de limpeza pendente;
- bloqueio de pedidos;
- ausência de consumo de estoque na manutenção;
- ausência de alteração de crédito;
- limpeza em manutenção;
- rota alternativa `/operador/manutencao/limpeza`.

## 12. Autenticação e reabastecimento

Arquivo:

```text
tests/test_06_operador_auth_estoque.py
```

Casos coletados: **60**.

### RN11: autenticação

Testam-se:

- login com credenciais corretas;
- login com usuário ou senha incorretos;
- login sem corpo;
- todas as rotas de operador sem token;
- três formas de cabeçalho inválido;
- token válido;
- ausência de efeitos em ações não autorizadas;
- rotas públicas sem token;
- consistência entre estoque público e estoque do operador.

As rotas de operador são parametrizadas por método, URL e corpo.

As combinações de cabeçalho e rota geram vários casos executáveis de uma mesma função.

### RN09: reabastecimento

Testam-se:

- reabastecimento fora de manutenção;
- aumento correto do reservatório;
- completar exatamente a capacidade;
- uma unidade acima da capacidade;
- reservatório cheio;
- quantidade zero ou negativa;
- quantidade não numérica;
- item inexistente;
- bloqueio após sair da manutenção;
- reabastecimento permitido ao entrar novamente.

### Alertas

São testados limites estritos:

- igualdade ao limite não ativa o alerta;
- valor abaixo do limite ativa;
- somente o reservatório afetado muda;
- reabastecimento remove o alerta;
- todos os níveis ficam dentro da capacidade;
- valores de limite são menores que a capacidade.

## 13. Preço e relatório

Arquivo:

```text
tests/test_07_preco_relatorio.py
```

Casos coletados: **26**.

### RN10: alteração de preço

Testam-se:

- alteração refletida no cardápio;
- preservação dos preços das outras bebidas;
- preço novo cobrado no próximo pedido;
- crédito insuficiente após aumento;
- redução válida;
- preço zero;
- preço negativo;
- mais de duas casas decimais;
- texto inválido;
- valor nulo;
- bebida inexistente;
- alteração durante manutenção.

O preço é persistido no cardápio e na própria linha do pedido. Relatórios posteriores usam o preço registrado no pedido.

### RN12: relatório

Testam-se:

- relatório vazio;
- quantidade total;
- receita total;
- detalhe por bebida;
- cancelados excluídos;
- períodos sem venda;
- período de um único dia;
- vendas em datas diferentes;
- preço histórico da época da venda;
- pedido ainda em preparo excluído;
- início posterior ao fim;
- parâmetros inválidos;
- parâmetros ausentes.

O período é enviado pelos parâmetros `inicio` e `fim`, no formato `AAAA-MM-DD`.

Pedidos cancelados não entram no relatório.

## 14. Persistência

Arquivo:

```text
tests/test_08_persistencia.py
```

Casos coletados: **9**.

São testadas:

- persistência de crédito;
- persistência de estoque;
- persistência de pedido e seu status;
- persistência do estado de manutenção;
- persistência do contador de limpeza;
- persistência de preço;
- continuidade dos IDs;
- relatório após reinício;
- invalidação do token em memória.

O método `reiniciar()`:

1. fecha o lifespan;
2. mantém o mesmo banco;
3. cria um novo `TestClient`;
4. executa novamente o lifespan;
5. executa `init.sql` de forma aditiva.

O estado sobrevive porque está no MySQL. O token não sobrevive porque está em `app.state.operator_token`.

## 15. Estratégia de isolamento

Cada caso executável é isolado pelo fixture `m`.

Portanto:

- não existe estado compartilhado entre testes;
- o banco é recriado antes de cada caso;
- o token é resetado;
- o pool é fechado ao fim;
- o MySQL não recebe dados reais;
- testes que usam reinicialização mantêm o mesmo banco apenas dentro do próprio caso.

Esse isolamento é forte, mas exige:

- MySQL ativo;
- permissões de `CREATE/DROP DATABASE`;
- credenciais configuradas;
- usuário com acesso ao banco de teste.

## 16. Assertivas reutilizáveis

O módulo de suporte fornece duas funções principais:

### `assert_erro(resp, status, codigo=None)`

Verifica:

- status HTTP exato;
- corpo como objeto JSON;
- presença de mensagem em `mensagem` ou `detail`;
- código opcional em `erro` ou `codigo`.

### `assert_regra_violada(resp)`

Verifica respostas cuja especificação deixa o status HTTP não totalmente determinado.

Aceita:

```text
409
422
503
```

Também exige uma mensagem legível no corpo.

## 17. Exemplo de execução completa de um teste

Considere o teste de criação de cappuccino:

1. fixture recria o banco;
2. `m.inserir(10.00)` envia `POST /credito`;
3. `m.pedir(4, 2)` envia `POST /pedidos`;
4. a API valida açúcar, estoque e crédito;
5. a transação SQL debita estoque e crédito;
6. o pedido é criado;
7. a máquina passa a `PREPARANDO`;
8. `m.esperar(12)` desloca o tempo no banco;
9. `m.pedido(1)` reconcilia o pedido vencido;
10. o pedido passa a `CONCLUIDO`;
11. o saldo e o estoque são comparados.

Os testes não conferem apenas o status: eles confirmam efeitos colaterais e ausência de efeitos em casos recusados.

## 18. Cobertura funcional observada

Os grupos cobrem:

- estados da máquina;
- transições válidas e inválidas;
- autenticação;
- cartão de crédito interno;
- cardápio;
- estoque;
- consumo de insumos;
- preço;
- pedidos;
- cancelamento;
- preparo;
- limpeza;
- manutenção;
- relatório;
- reinicialização;
- persistência;
- validação de entrada;
- limite e boundary conditions.

## 19. Limitações da suíte

A suíte não substitui:

- testes de carga;
- testes de concorrência com muitas conexões simultâneas;
- testes de segurança com vetores extensos;
- testes de expiração do token;
- testes de múltiplos processos/Uvicorn workers;
- testes de recuperação após falha de MySQL;
- testes de migração em versões antigas detalhadas;
- testes de latência;
- testes de performance de relatório em grandes volumes.

Alguns testes também são acoplados ao número de IDs e ao banco isolado.

O token é global por processo e não possui expiração. Esses comportamentos não são cobertos além da persistência em reinicialização.

## 20. Comandos úteis

Executar toda a suíte:

```bash
pytest -q
```

Executar apenas um arquivo:

```bash
pytest -q tests/test_03_pedidos.py
```

Executar uma função específica:

```bash
pytest -q tests/test_02_credito_troco.py::test_rn06_troco_devolve_todo_o_credito_e_zera
```

Executar casos parametrizados de uma função:

```bash
pytest -q tests/test_01_cardapio_status_estoque_inicial.py::test_cardapio_preco_e_tempo_de_cada_bebida
```

Mostrar seleção e resumo detalhado:

```bash
pytest -q -ra
```

Listar os casos sem executar:

```bash
pytest --collect-only -q
```

## 21. Conclusão

A suíte cobre a maior parte do comportamento funcional da máquina de café e passou com 231 casos.

Seu principal benefício é combinar requisições HTTP reais, MySQL real, lifespan real da API e reinicialização da aplicação em uma biblioteca de testes isolada.

O ponto mais sensível continua sendo a necessidade de MySQL com permissões administrativas. Fora isso, os testes são reproduzíveis, determinísticos e não dependem de espera em tempo real.
