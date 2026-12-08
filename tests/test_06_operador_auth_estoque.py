"""RN11 (autenticação), RN09 (reabastecimento) e alertas de nível baixo."""
import pytest

from suporte import (ALERTA, COD_CAPACIDADE, COD_NAO_AUTORIZADO, COD_NAO_ENCONTRADO, COD_VALIDACAO,
                     ESTOQUE_INICIAL, SENHA, USUARIO, assert_erro, assert_regra_violada)

ROTAS_OPERADOR = [
    ("get", "/operador/estoque", None),                           # enunciado: estoque do operador
    ("put", "/operador/produtos/1/preco", {"preco": 5.0}),
    ("post", "/operador/estoque/1/reabastecer", {"quantidade": 10}),
    ("post", "/operador/manutencao/entrar", None),
    ("post", "/operador/manutencao/sair", None),
    ("post", "/operador/limpeza", None),
    ("get", "/operador/relatorio?inicio=2026-03-01&fim=2026-03-31", None),
]


def _chamar(m, metodo, url, corpo, auth):
    if metodo == "get":
        return m.get(url, auth=auth)
    return getattr(m, metodo)(url, corpo, auth=auth)


# ------------------------------------------------------------ RN11: autenticação
def test_rn11_login_com_credenciais_corretas_devolve_token(m):
    r = m.post("/operador/login", {"usuario": USUARIO, "senha": SENHA})
    assert r.status == 200
    assert isinstance(r.corpo["access_token"], str) and len(r.corpo["access_token"]) > 10


@pytest.mark.parametrize("usuario,senha", [(USUARIO, "errada"), ("outro", SENHA), ("", ""), (USUARIO, "")])
def test_rn11_login_com_credenciais_erradas_retorna_401(m, usuario, senha):
    assert_erro(m.post("/operador/login", {"usuario": usuario, "senha": senha}), COD_NAO_AUTORIZADO)


def test_rn11_login_sem_corpo_nao_autentica(m):
    assert m.post("/operador/login", {}).status in {COD_VALIDACAO, COD_NAO_AUTORIZADO}


@pytest.mark.parametrize("metodo,url,corpo", ROTAS_OPERADOR)
def test_rn11_toda_rota_de_operador_sem_token_retorna_401(m, metodo, url, corpo):
    assert_erro(_chamar(m, metodo, url, corpo, auth=False), COD_NAO_AUTORIZADO)


@pytest.mark.parametrize("metodo,url,corpo", ROTAS_OPERADOR)
@pytest.mark.parametrize("cabecalho", ["Bearer token-falso", "token-sem-prefixo", "Basic abc"])
def test_rn11_toda_rota_de_operador_com_token_invalido_retorna_401(m, metodo, url, corpo, cabecalho):
    m.login()                                          # existe um token válido; o enviado é outro
    assert_erro(_chamar(m, metodo, url, corpo, auth=cabecalho), COD_NAO_AUTORIZADO)


def test_rn11_token_valido_acessa_rotas_de_operador(m):
    assert m.get("/operador/estoque", auth=True).status == 200


def test_rn11_rotas_de_operador_sem_token_nao_executam_a_acao(m):
    m.post("/operador/manutencao/entrar", None, auth=False)
    assert m.estado() == "PRONTA"
    m.post("/operador/estoque/1/reabastecer", {"quantidade": 10}, auth=False)
    m.put("/operador/produtos/1/preco", {"preco": 99.0}, auth=False)
    assert m.produtos()[1]["preco"] == pytest.approx(4.00)


def test_rn11_rotas_do_cliente_nao_exigem_token(m):
    assert m.get("/produtos").status == 200
    assert m.get("/status").status == 200
    assert m.post("/credito", {"denominacao": 1.0}).status == 200
    assert m.post("/credito/devolver").status == 200


def test_rn11_estoque_do_operador_tem_os_mesmos_reservatorios_do_publico(m):
    r = m.get("/operador/estoque", auth=True)
    assert r.status == 200
    assert sorted(x["id"] for x in r.corpo) == sorted(x["id"] for x in m.get("/estoque").corpo)


# ------------------------------------------------------------ RN09: reabastecimento
def test_rn09_reabastecer_fora_de_manutencao_e_recusado_e_nao_altera_estoque(m):
    m.comprar(4)
    antes = m.nivel("agua")
    assert_regra_violada(m.reabastecer("agua", 10))
    assert m.nivel("agua") == antes


def test_rn09_reabastecer_em_manutencao_soma_ao_nivel_atual(m):
    m.comprar(4)                                      # água 1960
    m.entrar_manutencao()
    assert m.reabastecer("agua", 30).status == 200
    assert m.nivel("agua") == 1990


def test_rn09_pode_completar_exatamente_ate_a_capacidade_boundary(m):
    m.comprar(4)                                      # água 1960
    m.entrar_manutencao()
    assert m.reabastecer("agua", 40).status == 200
    assert m.nivel("agua") == 2000


def test_rn09_um_a_mais_que_a_capacidade_retorna_422_e_nao_altera_boundary(m):
    m.comprar(4)                                      # água 1960
    m.entrar_manutencao()
    assert_erro(m.reabastecer("agua", 41), COD_CAPACIDADE)
    assert m.nivel("agua") == 1960


@pytest.mark.parametrize("item", sorted(ESTOQUE_INICIAL))
def test_rn09_reservatorio_cheio_nao_aceita_nem_uma_unidade(m, item):
    m.entrar_manutencao()
    assert_erro(m.reabastecer(item, 1), COD_CAPACIDADE)
    assert m.nivel(item) == ESTOQUE_INICIAL[item]


@pytest.mark.parametrize("quantidade", [0, -5, "dez", None])
def test_rn09_quantidade_invalida_retorna_400(m, quantidade):
    m.comprar(4)
    m.entrar_manutencao()
    assert_erro(m.reabastecer("agua", quantidade), COD_VALIDACAO)
    assert m.nivel("agua") == 1960


def test_rn09_item_inexistente_retorna_404(m):
    m.entrar_manutencao()
    assert_erro(m.post("/operador/estoque/999/reabastecer", {"quantidade": 10}, auth=True), COD_NAO_ENCONTRADO)


def test_rn09_reabastecer_e_bloqueado_de_novo_depois_de_sair_da_manutencao(m):
    m.comprar(4)
    m.entrar_manutencao()
    m.sair_manutencao()
    assert_regra_violada(m.reabastecer("agua", 10))
    m.entrar_manutencao()
    assert m.reabastecer("agua", 10).status == 200


# ------------------------------------------------------------ alertas de nível baixo
def test_alerta_nenhum_alerta_com_estoque_cheio(m):
    assert not any(x["nivelBaixo"] for x in m.estoque().values())


def test_alerta_acucar_so_acende_estritamente_abaixo_do_limite_boundary(m):
    m.comprar_varios(16, acucar=3)                    # 240 g usados -> 60 g (NÃO é "abaixo de 60")
    assert m.estoque()["acucar"]["atual"] == 60
    assert m.estoque()["acucar"]["nivelBaixo"] is False, m.estoque()["acucar"]["bruto"]
    m.comprar(1, acucar=1)                            # 55 g -> abaixo de 60
    assert m.estoque()["acucar"]["atual"] == 55
    assert m.estoque()["acucar"]["nivelBaixo"] is True, m.estoque()["acucar"]["bruto"]


def test_alerta_leite_acende_quando_fica_abaixo_de_200(m):
    m.comprar_varios(6, produto_id=5)                 # 6 x 120 = 720 -> 280 ml
    assert m.estoque()["leite"]["nivelBaixo"] is False, m.estoque()["leite"]["bruto"]
    m.comprar(5)                                      # 160 ml
    assert m.estoque()["leite"]["nivelBaixo"] is True, m.estoque()["leite"]["bruto"]


def test_alerta_so_acende_no_reservatorio_afetado(m):
    m.comprar_varios(7, produto_id=5)
    est = m.estoque()
    assert est["leite"]["nivelBaixo"] is True, est["leite"]["bruto"]
    assert est["agua"]["nivelBaixo"] is False, est["agua"]["bruto"]
    assert est["copos"]["nivelBaixo"] is False, est["copos"]["bruto"]


def test_alerta_apaga_depois_de_reabastecer(m):
    m.comprar_varios(7, produto_id=5)
    m.entrar_manutencao()
    m.reabastecer("leite", 840)
    assert m.estoque()["leite"]["nivelBaixo"] is False, m.estoque()["leite"]["bruto"]


def test_estoque_tem_atual_dentro_da_capacidade_e_limite_de_alerta_coerente(m):
    for item, dados in m.estoque().items():
        assert dados["capacidade"] == ESTOQUE_INICIAL[item]
        assert 0 <= dados["atual"] <= dados["capacidade"]
        assert ALERTA[item] < dados["capacidade"]
