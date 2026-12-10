# Análise Estática de Qualidade do Código

Data: 2026-12-10

## Escopo

A análise cobriu:

- todo o código Python de `src/`;
- todos os testes Python de `tests/`;
- diagnósticos Pylance/Pyright do workspace;
- dependências Python instaladas no ambiente atual;
- formatação e linting com Ruff;
- complexidade ciclomática com Radon;
- índice de manutenibilidade com Radon;
- métricas brutas e Halstead com Radon;
- limiar de complexidade com Xenon.

Nenhum arquivo de código foi alterado por esta análise.

## Correção aplicada e reanálise

Os **32 diagnósticos Ruff da análise anterior** foram corrigidos automaticamente:

```bash
ruff check src tests --fix
ruff format src tests
```

Depois foi executada a verificação final:

```bash
ruff check src tests
ruff format --check src tests
pytest -q
radon cc src tests -s -a
radon mi src tests -s
radon raw src tests -s
xenon --max-absolute B --max-modules B --max-average A src
```

### Comparação antes e depois

| Métrica | Antes da correção | Depois da correção |
|---|---:|---:|
| Diagnósticos Ruff | 32 | **0** |
| Arquivos Python sem formatação Ruff | 31 | **0** |
| Complexidade média Radon | A / 2,315 | A / 2,315 |
| Blocos com complexidade C no Xenon/Radon | 1 bloco de aplicação | **1 bloco de aplicação** |
| Blocos analisados por Radon | 314 | 314 |
| LOC em `src/` | 1.250 | 1.266 |
| LOC em `tests/` | 1.514 | 1.690 |
| LOC total | 2.764 | 2.956 |
| Testes aprovados | 231 | **231** |
| Avisos da suíte | 1 aviso de depreciação | 1 aviso de depreciação |

Os aumentos de LOC são principalmente efeitos visuais da formatação: quebras de linha, imports separados, chamadas de função em várias linhas e espaços em branco. O número de declarações e blocos não foi reduzido pela correção de lint.

### Correções aplicadas pelo Ruff

Todas as 32 violações anteriores foram removidas:

- 24 blocos de imports foram reorganizados com isort.
- 3 imports não usados foram removidos.
- 2 declarações `__all__` foram ordenadas.
- 2 construções verbose de `Decimal` foram simplificadas.
- 1 alias regex `re.I` foi substituído por `re.IGNORECASE`.

A formatação alterou 31 arquivos e deixou 8 já formatados.

### Resultado da complexidade

A correção não alterou a complexidade média nem a classificação do ponto mais complexo:

- `CafeService.criar_pedido`: **12**, rank C, antes e depois;
- média de complexidade: **A / 2,315**, antes e depois.
- Xenon continua reportando somente `criar_pedido` como acima do limite máximo B.

Não foi aplicada decomposição dessa função nesta etapa porque o pedido atual foi corrigir os resultados do Ruff e repetir a análise. A complexidade permanece como próximo item funcional/estrutural recomendado.

### Manutenibilidade antes e depois

Os principais indicadores de MI foram comparados na configuração Radon:

| Arquivo | MI antes | MI depois |
|---|---:|---:|
| `src/negocio/servicos/servicos.py` | 22,28 | 22,21 |
| `src/endpoints/endpoints.py` | 35,53 | 35,53 |
| `src/persistencia/repositorios/pedidos_repository.py` | 53,40 | 53,40 |
| `tests/test_03_pedidos.py` | 33,94 | 32,79 |
| `tests/suporte.py` | 36,32 | 34,79 |

Os valores podem mudar com LOC, comentários e volume de operadores após a formatação. Nenhuma alteração funcional de alto impacto foi feita.

## Metodologia detalhada

### 1. Preparação

A análise começou pela instalação local das ferramentas:

```bash
python -m pip install --user ruff radon xenon
```

Não foi necessário alterar `requirements.txt`, pois elas foram usadas como ferramentas auxiliares de análise do ambiente local.

### 2. Diagnóstico Pylance/Pyright

Foi consultado o método `workspace/diagnostic` do Pylance para todos os arquivos do workspace.

O objetivo foi verificar:

- imports não resolvidos;
- erros de sintaxe;
- variáveis e imports não usados;
- diagnósticos tipados retornados pelo servidor.

Os imports ausentes foram tratados como problema de ambiente do editor, não como falha da suíte. O Pylance atual estava apontando para `/usr/bin/python3`, enquanto pytest estava usando o Python do pyenv.

### 3. Testes funcionais

Antes e depois foi executada:

```bash
pytest -q
```

Os testes validaram o comportamento funcional enquanto a formatação e o lint foram aplicados.

Resultado em ambos os momentos:

```text
231 passed
1 warning
```

### 4. Ruff lint

O comando:

```bash
ruff check src tests --output-format concise
```

foi usado para localizar:

- imports não organizados;
- imports não usados;
- declarações exportadas fora da ordem;
- construções redundantes;
- flags regex preferenciais.

O relatório inicial produziu 32 erros. A correção foi aplicada com:

```bash
ruff check src tests --fix
```

A opção `--fix` foi usada porque todos os diagnósticos da execução eram marcados como seguros para correção automática pelo próprio Ruff.

Após a correção, o mesmo comando foi repetido sem `--fix`. O resultado final foi:

```text
All checks passed!
```

### 5. Ruff format

Foi aplicado:

```bash
ruff format src tests
```

Esse comando usa o formatador inspirado em Black e padroniza:

- espaçamento;
- quebras de chamada;
- organização visual de imports;
- largura de linha;
- vírgulas finais;
- divisão de estruturas de controle.

O estado final foi confirmado por:

```bash
ruff format --check src tests
```

Resultado:

```text
39 files already formatted
```

### 6. Radon cyclomatic complexity

Foi executado:

```bash
radon cc src tests -s -a
```

Para cada bloco analisável, Radon contou branches e condições. As classes de resultado são:

- A: baixa complexidade;
- B: moderada;
- C: considerável;
- D ou acima: alta.

A média foi calculada sobre 314 classes, funções e métodos.

A mesma análise foi usada para identificar o ponto C:

```text
CafeService.criar_pedido - C (12)
```

### 7. Radon Maintainability Index

Foi executado:

```bash
radon mi src tests -s
```

O MI combina:

- linhas físicas;
- LOC lógico;
- comentários;
- índice Halstead.

Quanto maior o valor, mais favorável é a estimativa de manutenção. Todos os arquivos permaneceram classificados como A, embora os valores possam diminuir em módulos maiores.

### 8. Radon raw metrics

Foi executado:

```bash
radon raw src tests -s
```

Ele contou:

- LOC físico;
- LLOC lógico;
- SLOC;
- comentários;
- linhas vazias;
- presença de múltiplas linhas.

Esses dados são sensíveis à formatação e não devem ser usados isoladamente como indicador de qualidade.

### 9. Radon Halstead

O Halstead foi calculado por:

```bash
radon hal src tests
```

Ele estima:

- vocabulário;
- comprimento;
- volume;
- dificuldade;
- esforço;
- tempo estimado;
- quantidade estimada de bugs.

Essas medidas são heurísticas matemáticas, não evidências diretas de defeitos.

### 10. Xenon

Foi executado:

```bash
xenon --max-absolute B --max-modules B --max-average A src
```

Os critérios foram:

- nenhum bloco acima de complexidade B;
- nenhum módulo acima de complexidade B;
- média máxima A.

O Xenon continuou falhando em:

```text
src/negocio/servicos/servicos.py:211 criar_pedido rank C
```

## Resumo executivo

O projeto apresenta boa modularização e baixa complexidade média. A maior parte dos blocos analisados recebeu classificação A ou B.

Os principais pontos encontrados são:

1. A análise anterior encontrou **32 violações Ruff**, todas concentradas em organização de imports e formatação.
2. Todas foram corrigidas; a análise atual encontra **0 violações** e **39 arquivos já formatados**.
3. **Uma função da aplicação**, `CafeService.criar_pedido`, excede o limite configurado no Xenon com complexidade C.
4. O código de aplicação não apresenta erro de sintaxe Pylance.
5. Pylance não está usando o ambiente Python com as dependências; os diagnósticos de imports ausentes não representam erros de execução do projeto.
6. A suíte completa já passou antes desta análise: **231 testes**.

## Quantidade e tamanho

| Área | Arquivos | LOC |
|---|---:|---:|
| `src/` | 29 | 1.250 |
| `tests/` | 10 | 1.514 |
| Total | 39 | 2.764 |

Os testes representam aproximadamente 54,8% das linhas Python e possuem maior concentração de código por volume. Isso é comum em uma suíte orientada a especificações, mas indica que alguns testes podem ser beneficiados por decomposição ou fixtures adicionais.

## Ruff

Ruff encontrou **32 diagnósticos** em `src/` e `tests/`.

### Distribuição

| Código | Quantidade | Categoria |
|---|---:|---|
| I001 | 24 | blocos de importação desorganizados |
| F401 | 3 | imports não usados |
| RUF022 | 2 | `__all__` não ordenado |
| FURB157 | 2 | construção verbose de `Decimal` |
| FURB167 | 1 | uso de alias de regex `re.I` |

Todos os 32 diagnósticos foram marcados pelo Ruff como corrigíveis automaticamente.

### Principais arquivos e ocorrências

Os imports desorganizados aparecem principalmente em:

- `src/main.py`;
- `src/endpoints/endpoints.py`;
- `src/negocio/servicos/servicos.py`;
- módulos `__init__.py`;
- módulos de estados e modelos;
- testes e `tests/suporte.py`.

Os imports não usados detectados são:

- `datetime.date`;
- `datetime.datetime`;
- `datetime.timedelta`.

Eles estão agrupados na linha de importação de `tests/suporte.py`.

Outras ocorrências localizadas:

- `Decimal(str(...))` em `CafeService.alterar_preco`, no entendimento do Ruff como construção verbose;
- `re.I` em `_checar_init_sql`, que pode ser substituído por `re.IGNORECASE`;
- `__all__` não ordenado em módulos de erros e estados.

### Formatação

O modo de verificação encontrou:

- **31 arquivos precisando de reformatação**;
- **8 arquivos já formatados**;
- **39 arquivos Python examinados**.

A maior parte da diferença é de espaçamento, quebras de linha e organização de imports. Não representa necessariamente erro funcional.

## Complexidade ciclomática

Radon analisou **314 classes, funções e métodos**.

### Resultado geral

- Complexidade média: **A (2,315)**
- Maioria dos blocos: classificação A;
- Alguns blocos: classificação B;
- Um bloco da aplicação: classificação C;
- Nenhum bloco com complexidade D ou E detectado.

A classificação Radon:

- A: complexidade baixa;
- B: complexidade moderada;
- C: complexidade considerável;
- D/E/F: complexidade elevada.

### Função com maior complexidade da aplicação

`CafeService.criar_pedido`, em `src/negocio/servicos/servicos.py`, foi medida com:

- complexidade: **12**;
- classificação Radon: **C**.

Ela concentra validação de açúcar, reconcilição da máquina, consulta e bloqueio de produto, leitura de estoque, construção de requisitos, validação de faltantes e crédito, cinco atualizações operacionais e criação do pedido.

O Xenon rejeita essa função ao usar o limite máximo B:

```text
src/negocio/servicos/servicos.py:201 criar_pedido has a rank of C
```

### Outras funções relevantes

Na aplicação:

- `CafeService.alterar_preco`: complexidade 7, rank B;
- `CafeService._reconciliar`: complexidade 6, rank B;
- `CafeService.listar_produtos`: complexidade 6, rank B;
- `operador_autenticado`: complexidade 6, rank B;
- `login`: complexidade 6, rank B;
- `tratar_erro_negocio`: complexidade 6, rank B.

Nos testes:

- `test_fluxo_completo_do_enunciado_secao_2_e_5`: complexidade 16, rank C;
- `test_rn12_detalhe_por_bebida`: complexidade 8, rank B;
- `_inicializar_banco_de_teste`: complexidade 9, rank B;
- `test_rn05_estorno_e_integral_mesmo_que_o_credito_total_passe_de_50`: complexidade 6, rank B;
- `test_reservatorios_iniciam_cheios_e_sem_alerta`: complexidade 6, rank B.

A complexidade dos testes não indica defeito por si só, mas os testes compostos tendem a ser mais difíceis de diagnosticar quando falham.

## Índice de Manutenibilidade

O índice de manutenibilidade do Radon classificou todos os arquivos analisados como rank A.

Entretanto, os valores numéricos mais baixos são os mais importantes:

| Arquivo | MI | Interpretação |
|---|---:|---|
| `src/negocio/servicos/servicos.py` | 22,28 | menor manutenção relativa da aplicação |
| `src/endpoints/endpoints.py` | 35,53 | concentração de rotas e tradução de erros |
| `src/persistencia/repositorios/pedidos_repository.py` | 53,40 | manutenção moderada |
| `tests/test_03_pedidos.py` | 33,94 | teste de maior volume |
| `tests/suporte.py` | 36,32 | infraestrutura extensa dos testes |

O ranking A representa uma interpretação formal do Radon, mas MI não substitui revisão humana. O módulo de serviço é o principal candidato a decomposição por responsabilidade.

## Métricas brutas

Totais gerais:

- **LOC:** 2.764;
- **LLOC:** 1.871;
- **SLOC:** 2.095;
- **linhas vazias:** 569;
- **comentários simples/multilinha:** 129.

Arquivos centrais:

| Arquivo | LOC | LLOC | SLOC | Comentários |
|---|---:|---:|---:|---:|
| `src/negocio/servicos/servicos.py` | 341 | 235 | 307 | 1 |
| `src/endpoints/endpoints.py` | 253 | 137 | 193 | 0 |
| `src/persistencia/repositorios/pedidos_repository.py` | 103 | 51 | 97 | 0 |
| `tests/suporte.py` | 432 | 305 | 294 | 46 |
| `tests/test_03_pedidos.py` | 281 | 206 | 198 | 20 |

Observações:

- `CafeService` concentra quase 341 linhas em um único módulo.
- A camada de endpoints possui pouca documentação interna e concentra muitas funções pequenas.
- Os repositórios são pequenos e repetitivos.
- `tests/suporte.py` é a maior infraestrutura de teste e concentra comportamento crítico da suíte.

## Métricas Halstead

As maiores estimativas de esforço ficaram em:

- `tests/test_03_pedidos.py`: volume 1755,09 e esforço 7438,80;
- `tests/suporte.py`: volume 930,14 e esforço 6323,88;
- `src/negocio/servicos/servicos.py`: volume 906,64 e esforço 6539,97;
- `tests/test_06_operador_auth_estoque.py`: volume 697,63 e esforço 3082,06;
- `src/endpoints/endpoints.py`: volume 146,72 e esforço 366,80.

Essas métricas são sensíveis ao tamanho e à variedade de operadores/operandos. Elas reforçam os mesmos hotspots já encontrados por LOC e complexidade.

## Pylance/Pyright

O workspace Pylance mostrou apenas diagnósticos de ambiente no momento da análise:

- imports ausentes de `dotenv`;
- imports ausentes de FastAPI/Pydantic;
- imports ausentes de `mysql`;
- imports ausentes de `pytest`;
- imports ausentes do TestClient;
- três imports não usados em `tests/suporte.py`.

Não foram encontrados diagnósticos Pylance de erro de sintaxe nos arquivos Python principais.

O Pylance está conectado a `/usr/bin/python3`, que não possui as dependências do ambiente virtual do projeto. Esse problema é de configuração do editor e não do código executável.

## Dependências

`python -m pip check` informou:

```text
No broken requirements found.
```

As ferramentas instaladas para esta análise não indicaram dependências conflitantes no ambiente atual.

## Xenon

Foi executado Xenon com os limites:

- complexidade absoluta máxima: B;
- complexidade média máxima: A;
- complexidade máxima por módulo: B.

O Xenon terminou com erro por encontrar:

```text
src/negocio/servicos/servicos.py:201 criar_pedido rank C
```

Os demais blocos avaliados atenderam aos limites informados.

## Code smells encontrados

### Alta prioridade de qualidade

1. `CafeService.criar_pedido` concentra validação, persistência e atualização de vários agregados em uma única função.

### Média prioridade de qualidade

1. Muitos imports não ordenados tornam a revisão visual menos previsível.
2. Vários arquivos não seguem o mesmo formato automático.
3. `CafeService` poderia ser dividido em serviços menores por área de responsabilidade.
4. `tests/test_03_pedidos.py` contém fluxos muito compostos.
5. `tests/suporte.py` concentra setup, HTTP, SQL e asserções em uma única infraestrutura.

### Baixa prioridade de qualidade

1. `re.I` pode ser substituído por `re.IGNORECASE`.
2. `__all__` pode ser mantido ordenado automaticamente.
3. Construções `Decimal` podem ser simplificadas conforme regra do Ruff.
4. Comentários são escassos em alguns módulos, mas o código possui nomes majoritariamente claros.

## Pontos positivos

- Nenhum bloco chegou a complexidade D/E/F no Radon.
- Complexidade média geral A.
- Xenon passou em todos os arquivos exceto um bloco conhecido.
- Nenhum erro de sintaxe Pylance encontrado.
- Nenhuma dependência quebrada segundo `pip check`.
- A suíte executa 231 testes completos.
- Repositórios pequenos e com responsabilidades bem separadas.
- Uso consistente de transações e repositórios no fluxo principal.
- Módulos vazios de organização não introduzem lógica artificial.

## Estado final

A qualidade geral é boa para o tamanho do projeto. O principal risco de manutenção não é a complexidade média, mas a concentração de responsabilidades em `CafeService.criar_pedido` e em módulos auxiliares de teste.

A maior intervenção recomendada seria padronizar formatação/imports e decompor `CafeService.criar_pedido`, mas a análise não encontrou evidência de falha funcional imediata.
