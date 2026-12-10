"""RN02 (aceite), RN03 (cobrança/consumo), RN04 (preparo) e validações de /pedidos."""

from datetime import datetime, timedelta

import pytest
from suporte import (
    COD_CREDITO_INSUF,
    COD_ESTOQUE_INSUF,
    COD_NAO_ENCONTRADO,
    COD_OCUPADA,
    COD_VALIDACAO,
    ESTOQUE_INICIAL,
    PRODUTOS,
    assert_erro,
    consumo_esperado,
)

TODOS = sorted(PRODUTOS)


def _dt(texto):
    return datetime.fromisoformat(texto.replace("Z", "")).replace(tzinfo=None)


# ---------------------------------------------------------------- fluxo do enunciado
def test_fluxo_completo_do_enunciado_secao_2_e_5(m):
    """Reproduz passo a passo o exemplo do enunciado (R$10, cappuccino, 2 açúcares)."""
    assert m.inserir(10.00) == pytest.approx(10.00)

    r = m.pedir(4, 2)
    assert r.status == 201
    assert r.corpo["id"] == 1
    assert r.corpo["nome_produto"].lower() == "cappuccino"
    assert r.corpo["quantidade_acucar"] == 2
    assert r.corpo["status"] == "EM_PREPARO"
    assert r.corpo["preco"] == pytest.approx(6.50)
    assert "previsao_termino" in r.corpo
    assert m.saldo() == pytest.approx(3.50)

    # máquina ocupada: expresso custa 4,00 e o crédito é 3,50, mas o erro esperado é 409
    assert_erro(m.pedir(1, 0), COD_OCUPADA, "MAQUINA_OCUPADA")

    m.esperar(12)
    consulta = m.pedido(1)
    assert consulta.status == 200
    assert consulta.corpo["id"] == 1
    assert consulta.corpo["status"] == "CONCLUIDO"

    assert_erro(m.pedir(5, 0), COD_CREDITO_INSUF, "CREDITO_INSUFICIENTE")

    t = m.troco()
    assert t.corpo["valor_devolvido"] == pytest.approx(3.50)
    assert t.corpo["credito"] == pytest.approx(0.0)

    assert m.niveis() == {
        "agua": 1960,
        "cafe": 492,
        "leite": 900,
        "chocolate": 395,
        "acucar": 290,
        "copos": 49,
    }


# ---------------------------------------------------------------- RN03: consumo exato
@pytest.mark.parametrize("acucar", [0, 1, 2, 3])
@pytest.mark.parametrize("pid", TODOS)
def test_rn03_consumo_de_estoque_e_debito_de_credito_para_cada_bebida_e_acucar(
    m, pid, acucar
):
    preco = PRODUTOS[pid][1]
    m.inserir(20.00)
    r = m.pedir(pid, acucar)
    assert r.status == 201
    assert r.corpo["preco"] == pytest.approx(preco)
    assert m.saldo() == pytest.approx(20.00 - preco)
    assert m.niveis() == consumo_esperado(pid, acucar)


def test_rn03_acucar_e_opcional_e_assume_zero(m):
    m.inserir(10.00)
    r = m.post("/pedidos", {"produto_id": 1})
    assert r.status == 201
    assert r.corpo["quantidade_acucar"] == 0
    assert m.nivel("acucar") == 300


def test_rn03_sobra_de_credito_permanece_e_serve_para_novo_pedido(m):
    m.inserir(10.00)
    assert m.pedir(1).status == 201  # 4,00 -> sobra 6,00
    m.esperar(6)
    assert m.saldo() == pytest.approx(6.00)
    assert m.pedir(3).status == 201  # café com leite 6,00 -> sobra 0
    assert m.saldo() == pytest.approx(0.0)


def test_rn02_credito_exatamente_igual_ao_preco_e_aceito(m):
    for v in (5.00, 1.00, 0.50):  # 6,50
        m.inserir(v)
    assert m.pedir(4).status == 201
    assert m.saldo() == pytest.approx(0.0)


def test_rn02_credito_abaixo_do_preco_e_recusado_boundary(m):
    for v in (2.00, 1.00, 0.50):  # 3,50 < 4,00 expresso
        m.inserir(v)
    assert_erro(m.pedir(1), COD_CREDITO_INSUF, "CREDITO_INSUFICIENTE")


# ---------------------------------------------------------------- RN02: recusas sem efeito colateral
def test_rn02_credito_insuficiente_nao_consome_nada_nem_cria_pedido_nem_muda_estado(m):
    m.inserir(2.00)
    assert_erro(m.pedir(4, 3), COD_CREDITO_INSUF, "CREDITO_INSUFICIENTE")
    assert m.saldo() == pytest.approx(2.00)
    assert m.niveis() == ESTOQUE_INICIAL
    assert m.estado() == "PRONTA"
    assert m.pedido(1).status == 404


def test_rn04_pedido_recusado_por_maquina_ocupada_nao_debita_nem_consome(m):
    m.inserir(20.00)
    assert m.pedir(1).status == 201
    antes, saldo = m.niveis(), m.saldo()
    assert_erro(m.pedir(2, 3), COD_OCUPADA, "MAQUINA_OCUPADA")
    assert m.saldo() == pytest.approx(saldo)
    assert m.niveis() == antes
    assert m.pedido(2).status == 404


# ---------------------------------------------------------------- RN04: preparo e tempo
def test_rn04_pedido_nasce_em_preparo_e_maquina_fica_preparando(m):
    m.inserir(10.00)
    r = m.pedir(4)
    assert r.corpo["status"] == "EM_PREPARO"
    assert m.estado() == "PREPARANDO"
    assert m.pedido(r.corpo["id"]).corpo["status"] == "EM_PREPARO"


@pytest.mark.parametrize("pid", TODOS)
def test_rn04_previsao_de_termino_e_inicio_mais_tempo_da_receita(m, pid):
    m.inserir(10.00)
    r = m.pedir(pid)
    assert _dt(r.corpo["previsao_termino"]) - _dt(r.corpo["data_hora"]) == timedelta(
        seconds=PRODUTOS[pid][2]
    )


@pytest.mark.parametrize("pid", TODOS)
def test_rn04_antes_do_fim_ainda_prepara_e_depois_do_fim_conclui(m, pid):
    """Margem de 3 s antes do fim: tolera banco/disco lentos (o relógio real continua andando)."""
    tempo = PRODUTOS[pid][2]
    m.inserir(10.00)
    pedido = m.pedir(pid).corpo["id"]

    m.esperar(tempo - 3)
    assert m.pedido(pedido).corpo["status"] == "EM_PREPARO"
    assert m.estado() == "PREPARANDO"

    m.esperar(4)
    assert m.pedido(pedido).corpo["status"] == "CONCLUIDO"
    assert m.estado() == "PRONTA"


def test_rn04_maquina_volta_a_pronta_so_consultando_status_sem_consultar_pedido(m):
    m.inserir(10.00)
    m.pedir(1)
    m.esperar(6)
    assert m.estado() == "PRONTA"


def test_rn04_apos_concluir_aceita_novo_pedido(m):
    m.inserir(10.00)
    m.pedir(1)
    m.esperar(6)
    assert m.pedir(1).status == 201


def test_ids_de_pedido_sao_sequenciais(m):
    a = m.comprar(1)
    b = m.comprar(1)
    assert b["id"] == a["id"] + 1


# ---------------------------------------------------------------- validações
@pytest.mark.parametrize("acucar", [-1, 4, 10, "dois", None, 1.5])
def test_validacao_acucar_fora_de_0_a_3_ou_invalido(m, acucar):
    m.inserir(10.00)
    assert_erro(
        m.post("/pedidos", {"produto_id": 1, "quantidade_acucar": acucar}),
        COD_VALIDACAO,
    )
    assert m.saldo() == pytest.approx(10.00)
    assert m.nivel("copos") == 50


@pytest.mark.parametrize(
    "corpo", [{}, {"quantidade_acucar": 0}, {"produto_id": "abc"}, {"produto_id": None}]
)
def test_validacao_corpo_sem_produto_ou_produto_invalido(m, corpo):
    m.inserir(10.00)
    assert_erro(m.post("/pedidos", corpo), COD_VALIDACAO)


@pytest.mark.parametrize("pid", [0, -1])
def test_validacao_id_de_produto_nao_positivo(m, pid):
    m.inserir(10.00)
    assert_erro(m.pedir(pid, 0), COD_VALIDACAO)


@pytest.mark.parametrize("pid", [6, 99])
def test_bebida_inexistente_retorna_404(m, pid):
    m.inserir(10.00)
    assert_erro(m.pedir(pid, 0), COD_NAO_ENCONTRADO)
    assert m.saldo() == pytest.approx(10.00)


def test_consultar_pedido_inexistente_retorna_404(m):
    assert_erro(m.pedido(999), COD_NAO_ENCONTRADO)


def test_consultar_pedido_com_id_nao_numerico_retorna_erro_de_cliente(m):
    assert m.get("/pedidos/abc").status in {COD_VALIDACAO, 404}


def test_listar_pedidos_mostra_os_pedidos_criados(m):
    m.comprar(1)
    m.comprar(2)
    r = m.get("/pedidos")
    assert r.status == 200
    assert sorted(p["id"] for p in r.corpo) == [1, 2]


# ---------------------------------------------------------------- estoque insuficiente (RN02)
def _esgotar_leite(m):
    """Chocolate quente usa 120 ml de leite: 8 pedidos = 960 ml, sobram 40 ml (< 120)."""
    for _ in range(8):
        m.comprar(5)
    assert m.nivel("leite") == 40


def test_rn02_estoque_insuficiente_de_ingrediente_nao_debita_nem_consome(m):
    _esgotar_leite(m)
    antes = m.niveis()
    m.inserir(10.00)
    r = m.pedir(5)
    assert_erro(r, COD_ESTOQUE_INSUF)
    assert (r.corpo.get("erro") or r.corpo.get("codigo")) != "MAQUINA_OCUPADA"
    assert m.saldo() == pytest.approx(10.00)
    assert m.niveis() == antes
    assert m.estado() == "PRONTA"


def test_rn10_cardapio_marca_indisponivel_so_o_que_depende_do_ingrediente_esgotado(m):
    _esgotar_leite(m)
    assert {pid: p["disponivel"] for pid, p in m.produtos().items()} == {
        1: True,
        2: True,
        3: False,
        4: False,
        5: False,
    }


def test_rn10_bebida_sem_leite_continua_sendo_vendida_com_leite_esgotado(m):
    _esgotar_leite(m)
    m.inserir(10.00)
    assert m.pedir(1).status == 201


def test_rn10_bebida_volta_a_ficar_disponivel_apos_reabastecer(m):
    _esgotar_leite(m)
    m.entrar_manutencao()
    assert m.reabastecer("leite", 960).status == 200
    m.sair_manutencao()
    assert all(p["disponivel"] for p in m.produtos().values())


def test_rn02_estoque_insuficiente_de_acucar_recusa_so_pedidos_que_precisam_dele(m):
    for _ in range(20):  # 20 x 3 porções x 5 g = 300 g
        m.comprar(1, acucar=3)
    assert m.nivel("acucar") == 0
    m.inserir(10.00)
    assert_erro(m.pedir(1, 1), COD_ESTOQUE_INSUF)  # precisa de 5 g, só há 0
    assert m.saldo() == pytest.approx(10.00)
    assert m.pedir(1, 0).status == 201  # sem açúcar ainda funciona


def test_rn02_acucar_exatamente_suficiente_e_aceito_boundary(m):
    for _ in range(19):  # 285 g consumidos -> sobram 15 g
        m.comprar(1, acucar=3)
    assert m.nivel("acucar") == 15
    m.inserir(10.00)
    assert m.pedir(1, 3).status == 201  # usa exatamente os 15 g restantes
    assert m.nivel("acucar") == 0


def test_rn02_ultimo_copo_e_aceito_e_depois_recusa(m):
    # 50 copos; a limpeza obrigatória trava em 30 preparos, então limpamos no meio do caminho.
    m.levar_ate_limpeza()
    m.entrar_manutencao()
    m.limpar()
    assert m.reabastecer("agua", 1200).status == 200
    assert m.reabastecer("cafe", 240).status == 200
    m.sair_manutencao()
    m.comprar_varios(19)  # 49 copos usados
    assert m.nivel("copos") == 1
    m.inserir(10.00)
    assert m.pedir(1).status == 201  # último copo
    assert m.nivel("copos") == 0
    m.esperar(6)
    assert m.nivel("agua") > 40 and m.nivel("cafe") > 8
    assert_erro(
        m.pedir(1), COD_ESTOQUE_INSUF
    )  # só falta o copo: água, café e crédito sobram
