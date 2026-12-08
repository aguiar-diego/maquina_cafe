"""RN10 (alteração de preço) e RN12 (relatório)."""
from datetime import timedelta

import pytest

from suporte import COD_CREDITO_INSUF, COD_NAO_ENCONTRADO, COD_VALIDACAO, assert_erro


# ------------------------------------------------------------ RN10: preço
def test_rn10_alterar_preco_reflete_no_cardapio(m):
    assert m.definir_preco(1, 5.50).status == 200
    assert m.produtos()[1]["preco"] == pytest.approx(5.50)


def test_rn10_alterar_preco_nao_muda_o_preco_das_outras_bebidas(m):
    m.definir_preco(1, 5.50)
    assert m.produtos()[2]["preco"] == pytest.approx(4.50)


def test_rn10_pedido_posterior_cobra_o_novo_preco(m):
    m.definir_preco(1, 5.50)
    m.inserir(10.00)
    r = m.pedir(1)
    assert r.corpo["preco"] == pytest.approx(5.50)
    assert m.saldo() == pytest.approx(4.50)


def test_rn10_preco_novo_maior_pode_tornar_credito_insuficiente(m):
    m.definir_preco(1, 9.00)
    m.inserir(5.00)
    assert_erro(m.pedir(1), COD_CREDITO_INSUF, "CREDITO_INSUFICIENTE")


def test_rn10_preco_pode_ser_reduzido(m):
    m.definir_preco(1, 0.50)
    m.inserir(0.50)
    assert m.pedir(1).status == 201


@pytest.mark.parametrize("preco", [0, -1, -0.01, 5.555, "caro", None])
def test_rn10_preco_zero_negativo_ou_invalido_e_recusado_e_nao_altera(m, preco):
    assert_erro(m.definir_preco(1, preco), COD_VALIDACAO)
    assert m.produtos()[1]["preco"] == pytest.approx(4.00)


def test_rn10_preco_de_bebida_inexistente_retorna_404(m):
    assert_erro(m.definir_preco(42, 5.00), COD_NAO_ENCONTRADO)


def test_rn10_alterar_preco_funciona_em_manutencao(m):
    m.entrar_manutencao()
    assert m.definir_preco(2, 5.00).status == 200


# ------------------------------------------------------------ RN12: relatório
def _janela_hoje(m):
    h = m.hoje()
    return h - timedelta(days=1), h + timedelta(days=1)


def test_rn12_relatorio_vazio_sem_vendas(m):
    r = m.relatorio(*_janela_hoje(m))
    assert r.status == 200
    assert r.corpo["quantidade_total"] == 0
    assert r.corpo["receita_total"] == pytest.approx(0.0)
    assert r.corpo["por_bebida"] == []


def _vendas(m):
    m.comprar(1)
    m.comprar(1)
    m.comprar(4, acucar=1)


def test_rn12_totais_de_quantidade_e_faturamento(m):
    _vendas(m)
    r = m.relatorio(*_janela_hoje(m))
    assert r.corpo["quantidade_total"] == 3
    assert r.corpo["receita_total"] == pytest.approx(14.50)       # 4 + 4 + 6,50


def test_rn12_detalhe_por_bebida(m):
    _vendas(m)
    nomes = {pid: p["nome"] for pid, p in m.produtos().items()}     # nomes como o cardápio os exibe
    por = {b["nome_produto"]: b for b in m.relatorio(*_janela_hoje(m)).corpo["por_bebida"]}
    assert set(por) == {nomes[1], nomes[4]}                          # expresso e cappuccino
    assert por[nomes[1]]["quantidade"] == 2
    assert por[nomes[1]]["receita"] == pytest.approx(8.00)
    assert por[nomes[4]]["quantidade"] == 1
    assert por[nomes[4]]["receita"] == pytest.approx(6.50)


def test_rn12_pedidos_cancelados_nao_entram_no_relatorio(m):
    _vendas(m)
    m.inserir(10.00)
    m.cancelar(m.pedir(5).corpo["id"])
    m.troco()
    r = m.relatorio(*_janela_hoje(m))
    assert r.corpo["quantidade_total"] == 3
    assert r.corpo["receita_total"] == pytest.approx(14.50)
    nome_chocolate = m.produtos()[5]["nome"]
    assert all(b["nome_produto"] != nome_chocolate for b in r.corpo["por_bebida"])


def test_rn12_periodo_sem_vendas_retorna_zero(m):
    _vendas(m)
    h = m.hoje()
    for ini, fim in ((h + timedelta(days=1), h + timedelta(days=9)), (h - timedelta(days=9), h - timedelta(days=1))):
        r = m.relatorio(ini, fim)
        assert r.status == 200
        assert r.corpo["quantidade_total"] == 0
        assert r.corpo["receita_total"] == pytest.approx(0.0)


def test_rn12_periodo_de_um_dia_so_inclui_o_proprio_dia(m):
    m.comprar(1)
    h = m.hoje()
    assert m.relatorio(h, h).corpo["quantidade_total"] == 1


def test_rn12_vendas_de_dias_diferentes_entram_so_no_periodo_certo(m):
    m.comprar(1)                                   # 4,00
    m.recuar_dias(5)                               # essa venda passa a ser de 5 dias atrás
    m.comprar(2)                                   # 4,50 (hoje)
    h = m.hoje()
    antiga = m.relatorio(h - timedelta(days=6), h - timedelta(days=4)).corpo
    recente = m.relatorio(h - timedelta(days=1), h).corpo
    ambas = m.relatorio(h - timedelta(days=6), h).corpo
    assert (antiga["quantidade_total"], antiga["receita_total"]) == (1, pytest.approx(4.00))
    assert (recente["quantidade_total"], recente["receita_total"]) == (1, pytest.approx(4.50))
    assert (ambas["quantidade_total"], ambas["receita_total"]) == (2, pytest.approx(8.50))


def test_rn12_usa_o_preco_da_epoca_da_venda_e_nao_o_preco_atual(m):
    m.comprar(1)                                   # vendido a 4,00
    m.definir_preco(1, 5.00)
    m.comprar(1)                                   # vendido a 5,00
    assert m.relatorio(*_janela_hoje(m)).corpo["receita_total"] == pytest.approx(9.00)


def test_rn12_pedido_ainda_em_preparo_nao_e_contado_como_venda_concluida(m):
    m.inserir(10.00)
    m.pedir(1)
    assert m.relatorio(*_janela_hoje(m)).corpo["quantidade_total"] == 0


@pytest.mark.parametrize("params", [{"inicio": "2026-03-31", "fim": "2026-03-01"},
                                    {"inicio": "ontem", "fim": "hoje"},
                                    {"inicio": "2026-03-01"},
                                    {}])
def test_rn12_periodo_invalido_ou_ausente_retorna_400(m, params):
    assert_erro(m.get("/operador/relatorio", auth=True, params=params), COD_VALIDACAO)
