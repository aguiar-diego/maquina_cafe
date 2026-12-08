"""RN05 - Cancelamento."""
import pytest

from suporte import (COD_NAO_ENCONTRADO, STATUS_CANCELADO, assert_erro, assert_regra_violada,
                     consumo_esperado)


def test_rn05_cancelar_pedido_em_preparo_devolve_valor_ao_credito(m):
    m.inserir(10.00)
    pedido = m.pedir(4, 2).corpo["id"]               # 6,50 -> sobra 3,50
    r = m.cancelar(pedido)
    assert r.status == 200
    assert r.corpo["status"] == STATUS_CANCELADO
    assert m.saldo() == pytest.approx(10.00)


def test_rn05_cancelar_nao_devolve_ingredientes_ao_estoque(m):
    m.inserir(10.00)
    pedido = m.pedir(4, 2).corpo["id"]
    m.cancelar(pedido)
    assert m.niveis() == consumo_esperado(4, 2)


def test_rn05_cancelar_devolve_maquina_ao_estado_pronta_imediatamente(m):
    m.inserir(10.00)
    pedido = m.pedir(4).corpo["id"]
    assert m.estado() == "PREPARANDO"
    m.cancelar(pedido)
    assert m.estado() == "PRONTA"


def test_rn05_pedido_cancelado_continua_cancelado_mesmo_apos_o_tempo_de_preparo(m):
    m.inserir(10.00)
    pedido = m.pedir(4).corpo["id"]
    m.cancelar(pedido)
    assert m.pedido(pedido).corpo["status"] == STATUS_CANCELADO
    m.esperar(60)
    assert m.pedido(pedido).corpo["status"] == STATUS_CANCELADO
    assert m.estado() == "PRONTA"


def test_rn05_apos_cancelar_a_maquina_aceita_novo_pedido(m):
    m.inserir(10.00)
    pedido = m.pedir(4).corpo["id"]
    m.cancelar(pedido)
    assert m.pedir(1).status == 201


def test_rn05_nao_cancela_pedido_ja_concluido(m):
    m.inserir(10.00)
    pedido = m.pedir(1).corpo["id"]
    m.esperar(6)                                      # concluído, sem nem consultar o pedido
    saldo = m.saldo()
    assert_regra_violada(m.cancelar(pedido))
    assert m.saldo() == pytest.approx(saldo)          # nada foi devolvido
    assert m.pedido(pedido).corpo["status"] == "CONCLUIDO"


def test_rn05_nao_cancela_duas_vezes_nem_devolve_o_valor_duas_vezes(m):
    m.inserir(10.00)
    pedido = m.pedir(4).corpo["id"]
    assert m.cancelar(pedido).status == 200
    assert_regra_violada(m.cancelar(pedido))
    assert m.saldo() == pytest.approx(10.00)


def test_rn05_cancelar_pedido_inexistente_retorna_404(m):
    assert_erro(m.cancelar(123), COD_NAO_ENCONTRADO)


def test_rn05_pedido_cancelado_nao_conta_como_preparo_concluido_para_a_limpeza(m):
    m.comprar_varios(29)
    m.inserir(10.00)
    pedido = m.pedir(1).corpo["id"]                   # 30º pedido, mas será cancelado
    m.cancelar(pedido)
    m.esperar(60)
    assert m.estado() == "PRONTA"                     # só 29 preparos CONCLUÍDOS
    assert m.preparos() == 29
    m.pedir(1)
    m.esperar(6)
    assert m.estado() == "AGUARDANDO_LIMPEZA"         # o 30º concluído de verdade


def test_rn05_estorno_e_integral_mesmo_que_o_credito_total_passe_de_50(m):
    """O limite de R$ 50 vale para INSERÇÃO (RN01); RN05 manda devolver o valor do pedido."""
    m.inserir(10.00)
    pedido = m.pedir(4, 0).corpo["id"]                # 6,50 -> saldo 3,50
    for v in (20.00, 20.00, 5.00, 1.00, 0.50):        # 3,50 + 46,50 = 50,00 (inserção durante preparo)
        r = m.post("/credito", {"denominacao": v})
        if r.status != 200:
            pytest.skip("esta implementação não aceita crédito durante o preparo")
    assert m.saldo() == pytest.approx(50.00)
    assert m.cancelar(pedido).status == 200
    assert m.saldo() == pytest.approx(56.50)          # nenhum centavo pode se perder
