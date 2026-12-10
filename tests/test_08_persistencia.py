"""Requisito de engenharia: estado sobrevive à reinicialização da API.

`reiniciar()` fecha a API e a sobe de novo sobre o MESMO banco; o init.sql roda outra vez,
então estes testes também garantem que o init.sql NÃO apaga nem recria os dados existentes.
"""

import pytest


def test_persistencia_credito_sobrevive_ao_reinicio(m):
    m.inserir(10.00)
    m.reiniciar()
    assert m.saldo() == pytest.approx(10.00)


def test_persistencia_estoque_sobrevive_ao_reinicio(m):
    m.comprar(4, acucar=2)
    antes = m.niveis()
    m.reiniciar()
    assert m.niveis() == antes
    assert antes["agua"] == 1960


def test_persistencia_pedido_e_seu_status_sobrevivem_ao_reinicio(m):
    m.inserir(10.00)
    pedido = m.pedir(4).corpo["id"]
    m.reiniciar()
    assert m.pedido(pedido).corpo["status"] == "EM_PREPARO"
    assert m.estado() == "PREPARANDO"
    m.esperar(13)
    assert m.pedido(pedido).corpo["status"] == "CONCLUIDO"
    assert m.estado() == "PRONTA"


def test_persistencia_estado_de_manutencao_sobrevive_ao_reinicio(m):
    m.entrar_manutencao()
    m.reiniciar()
    assert m.estado() == "MANUTENCAO"


def test_persistencia_contador_de_limpeza_sobrevive_ao_reinicio(m):
    m.comprar_varios(29)
    m.reiniciar()
    assert m.estado() == "PRONTA"
    assert m.preparos() == 29
    m.comprar(1)
    assert m.estado() == "AGUARDANDO_LIMPEZA"


def test_persistencia_preco_alterado_sobrevive_ao_reinicio(m):
    m.definir_preco(1, 5.50)
    m.reiniciar()
    assert m.produtos()[1]["preco"] == pytest.approx(5.50)


def test_persistencia_ids_de_pedido_continuam_apos_reinicio_sem_repetir(m):
    primeiro = m.comprar(1)["id"]
    m.reiniciar()
    assert m.comprar(1)["id"] == primeiro + 1


def test_persistencia_relatorio_enxerga_vendas_anteriores_ao_reinicio(m):
    m.comprar(1)
    m.reiniciar()
    h = m.hoje()
    from datetime import timedelta

    assert m.relatorio(h - timedelta(days=1), h).corpo["quantidade_total"] == 1


def test_persistencia_token_do_operador_exige_novo_login_apos_reinicio(m):
    m.login()
    antigo = m.token
    m.reiniciar()
    assert m.post("/operador/manutencao/entrar", auth=f"Bearer {antigo}").status == 401
    assert m.estado() == "PRONTA"
