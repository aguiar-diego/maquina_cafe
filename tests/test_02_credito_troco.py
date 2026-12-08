"""RN01 (crédito) e RN06 (troco)."""
import pytest

from suporte import COD_CREDITO_INSUF, COD_VALIDACAO, VALORES_ACEITOS, assert_erro


@pytest.mark.parametrize("valor", VALORES_ACEITOS)
def test_rn01_aceita_cada_valor_permitido(m, valor):
    r = m.post("/credito", {"denominacao": valor})
    assert r.status == 200
    assert r.corpo["credito"] == pytest.approx(valor)
    assert m.saldo() == pytest.approx(valor)


def test_rn01_credito_acumula(m):
    m.inserir(0.50)
    m.inserir(1.00)
    assert m.inserir(2.00) == pytest.approx(3.50)
    assert m.saldo() == pytest.approx(3.50)


@pytest.mark.parametrize("invalido", [0.25, 0.75, 1.50, 3, 15, 50, 100, 0, -1, -5.00])
def test_rn01_rejeita_valores_nao_aceitos_e_nao_altera_credito(m, invalido):
    m.inserir(5.00)
    assert_erro(m.post("/credito", {"denominacao": invalido}), COD_VALIDACAO)
    assert m.saldo() == pytest.approx(5.00)


@pytest.mark.parametrize("corpo", [{}, {"denominacao": None}, {"denominacao": "dez"}, {"valor": 10}])
def test_rn01_rejeita_corpo_malformado(m, corpo):
    assert_erro(m.post("/credito", corpo), COD_VALIDACAO)
    assert m.saldo() == pytest.approx(0.0)


def test_rn01_limite_de_50_reais_pode_ser_atingido_exatamente(m):
    m.inserir(20.00)
    m.inserir(20.00)
    assert m.inserir(10.00) == pytest.approx(50.00)


def test_rn01_nao_permite_ultrapassar_50_reais_e_mantem_saldo(m):
    for v in (20.00, 20.00, 10.00):
        m.inserir(v)
    r = m.post("/credito", {"denominacao": 0.50})
    assert r.status in {400, 409, 422}
    assert isinstance(r.corpo, dict)
    assert m.saldo() == pytest.approx(50.00)


def test_rn01_limite_considera_valor_que_estoura_por_pouco(m):
    for v in (20.00, 20.00, 5.00, 2.00, 2.00):      # 49,00
        m.inserir(v)
    r = m.post("/credito", {"denominacao": 2.00})   # 51,00 -> recusa
    assert r.status in {400, 409, 422}
    assert m.saldo() == pytest.approx(49.00)
    assert m.inserir(1.00) == pytest.approx(50.00)  # 50,00 exato é permitido


def test_rn06_troco_devolve_todo_o_credito_e_zera(m):
    m.inserir(10.00)
    m.inserir(5.00)
    r = m.troco()
    assert r.status == 200
    assert r.corpo["valor_devolvido"] == pytest.approx(15.00)
    assert r.corpo["credito"] == pytest.approx(0.0)
    assert m.saldo() == pytest.approx(0.0)


def test_rn06_troco_apos_pedido_devolve_so_a_sobra(m):
    m.inserir(10.00)
    assert m.pedir(4, 2).status == 201                # cappuccino 6,50
    r = m.troco()
    assert r.corpo["valor_devolvido"] == pytest.approx(3.50)
    assert r.corpo["credito"] == pytest.approx(0.0)


def test_rn06_troco_funciona_com_maquina_preparando(m):
    m.inserir(10.00)
    assert m.pedir(4).status == 201
    assert m.estado() == "PREPARANDO"
    r = m.troco()
    assert r.status == 200
    assert r.corpo["valor_devolvido"] == pytest.approx(3.50)


def test_rn06_apos_troco_nao_ha_credito_para_novo_pedido(m):
    m.inserir(10.00)
    m.troco()
    assert_erro(m.pedir(1), COD_CREDITO_INSUF, "CREDITO_INSUFICIENTE")


def test_rn06_troco_com_credito_zero_nao_quebra_e_devolve_zero(m):
    r = m.troco()
    assert r.status == 200
    assert r.corpo["valor_devolvido"] == pytest.approx(0.0)
