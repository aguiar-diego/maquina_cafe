"""Cardápio, status inicial e estado inicial dos reservatórios (seção 2 do enunciado, RN10)."""

import pytest
from suporte import ALERTA, CAMPO_TEMPO, ESTOQUE_INICIAL, PRODUTOS


def test_cardapio_tem_exatamente_as_cinco_bebidas(m):
    assert sorted(m.produtos()) == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("pid", sorted(PRODUTOS))
def test_cardapio_preco_e_tempo_de_cada_bebida(m, pid):
    _, preco, tempo, *_ = PRODUTOS[
        pid
    ]  # o formato do nome (ex.: cafe_expresso) é livre
    p = m.produtos()[pid]
    assert p["nome"]  # só exige que exista um nome
    assert p["preco"] == pytest.approx(preco)
    assert p[CAMPO_TEMPO] == tempo


def test_cardapio_inicia_com_todas_as_bebidas_disponiveis(m):
    assert all(p["disponivel"] is True for p in m.produtos().values())


def test_cardapio_e_publico_nao_exige_token(m):
    assert m.get("/produtos").status == 200


def test_status_inicial_pronta_sem_credito_e_sem_preparos(m):
    s = m.status()
    assert s["estado"] == "PRONTA"
    assert s["credito"] == pytest.approx(0.0)
    assert s["preparos_desde_limpeza"] == 0


def test_status_e_publico_nao_exige_token(m):
    assert m.get("/status").status == 200


def test_reservatorios_iniciam_cheios_e_sem_alerta(m):
    est = m.estoque()
    assert set(est) == set(ESTOQUE_INICIAL)
    for item, cheio in ESTOQUE_INICIAL.items():
        assert est[item]["atual"] == cheio
        assert est[item]["capacidade"] == cheio
        assert est[item]["nivelBaixo"] is False


def test_especificacao_dos_limites_de_alerta_usada_nos_testes():
    # Sanidade da própria especificação (evita typo nas constantes de suporte.py).
    assert ALERTA == {
        "agua": 400,
        "cafe": 100,
        "leite": 200,
        "chocolate": 80,
        "acucar": 60,
        "copos": 10,
    }
