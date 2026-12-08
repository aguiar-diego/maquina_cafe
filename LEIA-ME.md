# Testes da API da máquina de café

## Como usar
1. Copie `tests/`, `pytest.ini` e `requirements-test.txt` para a RAIZ do repositório
   (a pasta que contém a pasta do código, ex.: `backend/`, e a pasta `database/`).
   O `suporte.py` acha sozinho a pasta com `main.py` (`backend/`, `src/`, `app/` ou a raiz);
   se for outra, defina `APP_DIR=/caminho/da/pasta`.
2. `pip install -r requirements-test.txt` (além das dependências da própria API).
3. Tenha o MySQL rodando. O usuário de `config.DB_CONFIG` precisa poder
   `CREATE DATABASE` / `DROP DATABASE`. Os testes usam o banco `maquina_cafe_teste`
   (recriado a cada teste) e NUNCA tocam no banco real.
4. `pytest` ou `pytest --cov=backend --cov-report=term-missing --cov-report=html`

## Correções que os testes exigem (conforme o enunciado)
Aplique `correcoes_sugeridas.patch` (na pasta que contém `main.py`):
    patch -p1 < correcoes_sugeridas.patch
Sem ele, ~58 testes falham, todos por estas divergências do enunciado:
- validação devolve 422 (enunciado: 400);
- crédito insuficiente devolve 409 (enunciado: 402);
- estoque/copo insuficiente devolve 503 (enunciado: 409);
- reabastecer acima da capacidade deve ser 422 e dado inválido 400;
- falta GET /operador/estoque autenticado (RN11);
- cancelamento perdia dinheiro se saldo + estorno passasse de R$ 50 (RN05).

Se o grupo preferir manter algum código atual, mude a constante `COD_*` em
`tests/suporte.py` (um só lugar) e registre a decisão no README/documento de projeto.
