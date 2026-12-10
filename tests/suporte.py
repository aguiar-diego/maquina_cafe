"""
suporte.py - infraestrutura dos testes (única peça acoplada ao seu projeto).

Estratégia
  * Cada teste roda contra um banco MySQL NOVO e isolado ("maquina_cafe_teste"),
    nunca contra o banco real. O arquivo database/init.sql é executado pelo próprio
    lifespan da aplicação, exatamente como em produção.
  * O relógio do preparo é o NOW() do MySQL, então "esperar 12 s" é simulado
    deslocando para o passado as datas da tabela `pedidos` (sem time.sleep).
  * Os testes só falam com a API por HTTP (caixa-preta). O banco só é tocado para
    (1) recriar o schema e (2) avançar o relógio.

Pré-requisitos: MySQL rodando e um usuário (o de config.DB_CONFIG) com permissão
de CREATE/DROP DATABASE.
"""

import os
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# ----------------------------------------------------------------------------
# Localização do código da aplicação (pasta que contém main.py e config.py)
# ----------------------------------------------------------------------------
RAIZ = Path(__file__).resolve().parents[1]


def _achar_app_dir():
    env = os.environ.get("APP_DIR")
    candidatos = (
        [Path(env)] if env else [RAIZ / "backend", RAIZ / "src", RAIZ / "app", RAIZ]
    )
    for c in candidatos:
        if (c / "main.py").exists():
            return c.resolve()
    raise RuntimeError(
        "Não achei main.py. Defina a variável de ambiente APP_DIR com a pasta que o contém."
    )


APP_DIR = _achar_app_dir()
sys.path.insert(0, str(APP_DIR))

DB_TESTE = "maquina_cafe_teste"  # NUNCA o banco real
USUARIO = "operador-teste"
SENHA = "senha-teste"

# ----------------------------------------------------------------------------
# CONTRATO da sua API (já conferido no código enviado). Só mexa se mudar a API.
# ----------------------------------------------------------------------------
CAMPO_TEMPO = "tempo_preparo_s"  # item de GET /produtos
CAMPO_CAPACIDADE = "capacidade_maxima"  # item de GET /estoque
CAMPO_ALERTA = "alerta"  # item de GET /estoque: 1 quando o nível está baixo
STATUS_CANCELADO = "CANCELADO"

# Códigos HTTP esperados. Os valores abaixo são os do ENUNCIADO (tabela "Códigos de erro").
# Se o grupo decidir manter outro código, mude AQUI (um só lugar) e documente no README.
COD_VALIDACAO = (
    400  # dados inválidos (açúcar fora de 0-3, valor de crédito não aceito...)
)
COD_CREDITO_INSUF = 402  # crédito insuficiente
COD_ESTOQUE_INSUF = 409  # estoque/copo insuficiente
COD_CAPACIDADE = 422  # reabastecimento acima da capacidade
COD_OCUPADA = 409  # máquina preparando
COD_INDISPONIVEL = 503  # manutenção / aguardando limpeza
COD_NAO_ENCONTRADO = 404
COD_NAO_AUTORIZADO = 401
REGRA_VIOLADA = {409, 422, 503}  # casos em que o enunciado não fixa o código

# ----------------------------------------------------------------------------
# Dados do enunciado (seção 2): são a ESPECIFICAÇÃO, não mudam.
# ----------------------------------------------------------------------------
# id: (nome, preço, tempo_s, água, café, leite, chocolate)
PRODUTOS = {
    1: ("Café expresso", 4.00, 5, 40, 8, 0, 0),
    2: ("Café longo", 4.50, 8, 120, 8, 0, 0),
    3: ("Café com leite", 6.00, 10, 40, 8, 150, 0),
    4: ("Cappuccino", 6.50, 12, 40, 8, 100, 5),
    5: ("Chocolate quente", 7.00, 12, 50, 0, 120, 30),
}
ESTOQUE_INICIAL = {
    "agua": 2000,
    "cafe": 500,
    "leite": 1000,
    "chocolate": 400,
    "acucar": 300,
    "copos": 50,
}
ALERTA = {
    "agua": 400,
    "cafe": 100,
    "leite": 200,
    "chocolate": 80,
    "acucar": 60,
    "copos": 10,
}
VALORES_ACEITOS = [0.50, 1.00, 2.00, 5.00, 10.00, 20.00]


def consumo_esperado(produto_id, acucar):
    """Estoque esperado após UM pedido numa máquina recém-iniciada."""
    _, _, _, agua, cafe, leite, choc = PRODUTOS[produto_id]
    e = dict(ESTOQUE_INICIAL)
    e["agua"] -= agua
    e["cafe"] -= cafe
    e["leite"] -= leite
    e["chocolate"] -= choc
    e["acucar"] -= acucar * 5
    e["copos"] -= 1
    return e


def normalizar(texto):
    """Mesma normalização que o serviço usa para casar nomes de insumos."""
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", texto.casefold())
        if not unicodedata.combining(c)
    )


# ----------------------------------------------------------------------------
# Ambiente: importa a app, redireciona para o banco de teste, fixa credenciais
# ----------------------------------------------------------------------------
def preparar_ambiente():
    import config

    banco_real = config.DB_CONFIG.get("database")
    config.DB_CONFIG["database"] = (
        DB_TESTE  # o mesmo dict é usado por persistencia.conexao
    )
    import endpoints.endpoints as ep

    ep.OPERATOR_USERNAME = USUARIO  # valores lidos pelo login
    ep.OPERATOR_PASSWORD = SENHA
    _checar_init_sql(banco_real)
    import persistencia.conexao as cx

    cx.inicializar_banco = (
        _inicializar_banco_de_teste  # antes de importar main (ele importa por nome)
    )
    import main

    return main.app


def _caminho_init_sql():
    return APP_DIR.parent / "database" / "init.sql"


def _checar_init_sql(banco_real):
    """Recusa o init.sql se ele referenciar o banco real por nome (ex.: maquina_cafe.pedidos)."""
    import re

    init = _caminho_init_sql()
    if not init.exists() or not banco_real:
        return
    if re.search(
        rf"`?\b{re.escape(banco_real)}\b`?\s*\.\s*`?\w",
        init.read_text(encoding="utf-8"),
        re.IGNORECASE,
    ):
        raise RuntimeError(
            f"{init} usa nomes qualificados com o banco real ('{banco_real}.tabela'). "
            "Remova o prefixo do banco: os testes poderiam alterar o banco real."
        )


_COMANDOS_DE_BANCO = (
    "create database",
    "create schema",
    "drop database",
    "drop schema",
    "use",
)


def _inicializar_banco_de_teste(pool):
    """Igual a persistencia.conexao.inicializar_banco, mas PULA comandos que escolhem/criam o banco
    (CREATE DATABASE, DROP DATABASE, USE). Assim o init.sql roda só no banco de teste."""
    conexao = pool.get_connection()
    cursor = conexao.cursor(buffered=True)
    try:
        for comando in _caminho_init_sql().read_text(encoding="utf-8").split(";"):
            util = "\n".join(
                l for l in comando.splitlines() if not l.strip().startswith(("--", "#"))
            ).strip()
            if not util:
                continue
            primeira = util.split(None, 1)[0].lower()
            if primeira == "use" or util.lower().startswith(_COMANDOS_DE_BANCO[:-1]):
                continue
            cursor.execute(comando)
            while cursor.nextset():
                pass
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()


def _conectar(com_banco=True):
    import mysql.connector

    import config

    cfg = dict(config.DB_CONFIG)
    if not com_banco:
        cfg.pop("database", None)
    return mysql.connector.connect(**cfg)


def recriar_banco():
    assert DB_TESTE.endswith("_teste")
    con = _conectar(com_banco=False)
    try:
        cur = con.cursor()
        cur.execute(f"DROP DATABASE IF EXISTS `{DB_TESTE}`")
        cur.execute(f"CREATE DATABASE `{DB_TESTE}` CHARACTER SET utf8mb4")
        con.commit()
    finally:
        con.close()


def sql(comando, params=None, fetch=False) -> Any:
    con = _conectar()
    try:
        cur = con.cursor()
        cur.execute(comando, params or ())
        dados = cur.fetchall() if fetch else None
        con.commit()
        return dados
    finally:
        con.close()


# ----------------------------------------------------------------------------
# Cliente de teste
# ----------------------------------------------------------------------------
@dataclass
class Resp:
    status: int
    corpo: Any


class Maquina:
    """Fachada sobre a API: cada método é uma chamada HTTP ou uma ação composta."""

    def __init__(self, app):
        self.app = app
        self._ctx = None
        recriar_banco()
        self._abrir()

    # --- ciclo de vida ---------------------------------------------------
    def _abrir(self):
        from fastapi.testclient import TestClient

        self.app.state.operator_token = None  # token vive em memória: reinício apaga
        self._ctx = TestClient(self.app)
        self.http = self._ctx.__enter__()  # dispara o lifespan (pool + init.sql)
        self.token = None

    def _fechar(self):
        if self._ctx is not None:
            self._ctx.__exit__(None, None, None)
            self._ctx = None
        pool = getattr(self.app.state, "db_pool", None)
        if pool is not None:
            pool._remove_connections()  # evita estourar max_connections do MySQL

    def reiniciar(self):
        """Desliga e religa a API mantendo o MESMO banco (init.sql roda de novo)."""
        self._fechar()
        self._abrir()

    def fechar(self):
        self._fechar()

    # --- HTTP cru --------------------------------------------------------
    def _cab(self, auth):
        if auth is True:
            return {"Authorization": f"Bearer {self.token or self.login()}"}
        if isinstance(auth, str):
            return {"Authorization": auth}  # cabeçalho cru (token inválido)
        return {}

    @staticmethod
    def _fim(r):
        try:
            corpo = r.json()
        except ValueError:
            corpo = None
        return Resp(r.status_code, corpo)

    def get(self, url, auth=False, params=None):
        return self._fim(self.http.get(url, headers=self._cab(auth), params=params))

    def post(self, url, json=None, auth=False):
        return self._fim(self.http.post(url, json=json, headers=self._cab(auth)))

    def put(self, url, json=None, auth=False):
        return self._fim(self.http.put(url, json=json, headers=self._cab(auth)))

    # --- relógio simulado -----------------------------------------------
    def esperar(self, segundos):
        """Faz passar `segundos` para os pedidos: desloca data_hora e previsao_termino para o passado."""
        sql(
            "UPDATE pedidos SET "
            "data_hora = DATE_SUB(data_hora, INTERVAL %s SECOND), "
            "previsao_termino = DATE_SUB(previsao_termino, INTERVAL %s SECOND), "
            "data_conclusao = CASE "
            "WHEN data_conclusao IS NULL THEN NULL "
            "ELSE DATE_SUB(data_conclusao, INTERVAL %s SECOND) END",
            (int(segundos), int(segundos), int(segundos)),
        )

    def recuar_dias(self, dias):
        self.esperar(dias * 86400)

    def hoje(self):
        return sql("SELECT CURDATE()", fetch=True)[0][0]

    # --- cliente ---------------------------------------------------------
    def produtos(self):
        r = self.get("/produtos")
        assert r.status == 200
        return {p["id"]: p for p in r.corpo}

    def status(self):
        r = self.get("/status")
        assert r.status == 200
        return r.corpo

    def estado(self):
        return self.status()["estado"]

    def saldo(self):
        return self.status()["credito"]

    def preparos(self):
        return self.status()["preparos_desde_limpeza"]

    def inserir(self, valor):
        r = self.post("/credito", {"denominacao": valor})
        assert r.status == 200, f"inserir {valor}: {r}"
        return r.corpo["credito"]

    def pedir(self, produto_id, acucar=0):
        return self.post(
            "/pedidos", {"produto_id": produto_id, "quantidade_acucar": acucar}
        )

    def pedido(self, pedido_id):
        return self.get(f"/pedidos/{pedido_id}")

    def cancelar(self, pedido_id):
        return self.post(f"/pedidos/{pedido_id}/cancelar")

    def troco(self):
        return self.post("/credito/devolver")

    def comprar(self, produto_id=1, acucar=0, concluir=True):
        """Insere R$ 10, pede, (opcional) espera concluir e devolve o troco.
        Só use quando o pedido DEVE ser aceito."""
        self.inserir(10.00)
        r = self.pedir(produto_id, acucar)
        assert r.status == 201, f"comprar falhou: {r}"
        if concluir:
            self.esperar(PRODUTOS[produto_id][2] + 1)
            self.troco()
        return r.corpo

    def comprar_varios(self, n, produto_id=1, acucar=0):
        for _ in range(n):
            self.comprar(produto_id, acucar)

    # --- estoque ---------------------------------------------------------
    def estoque(self):
        """{'agua': {'id','nome','atual','capacidade','nivelBaixo',...}, ...} (GET /estoque)."""
        r = self.get("/estoque")
        assert r.status == 200
        saida = {}
        for linha in r.corpo:
            item = dict(linha)
            item["atual"] = linha["quantidade"]
            item["capacidade"] = linha[CAMPO_CAPACIDADE]
            item["nivelBaixo"] = _nivel_baixo(linha)
            item["bruto"] = linha  # linha original da API (para mensagens de erro)
            saida[normalizar(linha["nome"])] = item
        return saida

    def niveis(self):
        return {k: v["atual"] for k, v in self.estoque().items()}

    def nivel(self, item):
        return self.estoque()[item]["atual"]

    # --- operador --------------------------------------------------------
    def login(self, usuario=USUARIO, senha=SENHA):
        r = self.post("/operador/login", {"usuario": usuario, "senha": senha})
        if r.status == 200:
            self.token = r.corpo["access_token"]
            return self.token
        return r

    def tentar_entrar_manutencao(self):
        return self.post("/operador/manutencao/entrar", auth=True)

    def tentar_sair_manutencao(self):
        return self.post("/operador/manutencao/sair", auth=True)

    def entrar_manutencao(self):
        r = self.tentar_entrar_manutencao()
        assert r.status == 200, f"entrar manutenção: {r}"
        assert self.estado() == "MANUTENCAO"

    def sair_manutencao(self):
        r = self.tentar_sair_manutencao()
        assert r.status == 200, f"sair manutenção: {r}"

    def limpar(self):
        return self.post("/operador/limpeza", auth=True)

    def reabastecer(self, item, quantidade):
        return self.post(
            f"/operador/estoque/{self.estoque()[item]['id']}/reabastecer",
            {"quantidade": quantidade},
            auth=True,
        )

    def reabastecer_tudo(self):
        """Entra em manutenção, completa todos os reservatórios e sai."""
        self.entrar_manutencao()
        for item, dados in self.estoque().items():
            falta = dados["capacidade"] - dados["atual"]
            if falta > 0:
                assert self.reabastecer(item, falta).status == 200
        self.sair_manutencao()

    def definir_preco(self, produto_id, preco):
        return self.put(
            f"/operador/produtos/{produto_id}/preco", {"preco": preco}, auth=True
        )

    def relatorio(self, inicio, fim):
        return self.get(
            "/operador/relatorio",
            auth=True,
            params={"inicio": str(inicio), "fim": str(fim)},
        )

    def levar_ate_limpeza(self):
        """30 preparos concluídos -> máquina deve ficar AGUARDANDO_LIMPEZA."""
        self.comprar_varios(30)
        assert self.estado() == "AGUARDANDO_LIMPEZA"


def _nivel_baixo(linha):
    """Lê o alerta de nível baixo de GET /estoque (campo `alerta`, 0/1 ou bool)."""
    if CAMPO_ALERTA not in linha:
        raise AssertionError(
            f"GET /estoque não tem o campo '{CAMPO_ALERTA}' (campos: {list(linha)}). "
            "Ajuste CAMPO_ALERTA em suporte.py."
        )
    return bool(linha[CAMPO_ALERTA])


# ----------------------------------------------------------------------------
# Asserções reutilizáveis
# ----------------------------------------------------------------------------
def _mensagem(corpo):
    return (
        corpo.get("mensagem") or corpo.get("detail")
        if isinstance(corpo, dict)
        else None
    )


def assert_erro(resp, status, codigo=None):
    """Erro padronizado: status esperado + corpo JSON com mensagem; opcionalmente o código de negócio."""
    assert resp.status == status, f"esperado {status}, veio {resp.status}: {resp.corpo}"
    assert isinstance(resp.corpo, dict), (
        f"corpo de erro deve ser JSON objeto: {resp.corpo!r}"
    )
    assert _mensagem(resp.corpo), f"erro sem mensagem: {resp.corpo}"
    if codigo:
        assert (resp.corpo.get("erro") or resp.corpo.get("codigo")) == codigo, (
            resp.corpo
        )


def assert_regra_violada(resp):
    """Violação de regra de negócio cujo código HTTP o enunciado deixa livre."""
    assert resp.status in REGRA_VIOLADA, (
        f"esperado um de {REGRA_VIOLADA}, veio {resp.status}: {resp.corpo}"
    )
    assert _mensagem(resp.corpo)
