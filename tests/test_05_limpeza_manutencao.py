"""RN07 (limpeza obrigatória), RN08 (manutenção) e bloqueio de pedidos por estado."""
import pytest

from suporte import COD_INDISPONIVEL, assert_erro, assert_regra_violada


# ------------------------------------------------------------ RN07: contador de 30
def test_rn07_29_preparos_ainda_deixam_a_maquina_pronta(m):
    m.comprar_varios(29)
    assert m.estado() == "PRONTA"
    assert m.preparos() == 29
    m.inserir(10.00)
    assert m.pedir(1).status == 201


def test_rn07_30_preparos_concluidos_bloqueiam_a_maquina_para_limpeza(m):
    m.comprar_varios(30)
    assert m.estado() == "AGUARDANDO_LIMPEZA"
    assert m.preparos() == 30


def test_rn07_gatilho_so_ocorre_ao_concluir_o_30o_enquanto_prepara_continua_preparando(m):
    m.comprar_varios(29)
    m.inserir(10.00)
    m.pedir(1)                                        # 30º em andamento
    assert m.estado() == "PREPARANDO"
    m.esperar(6)
    assert m.estado() == "AGUARDANDO_LIMPEZA"


def test_rn07_aguardando_limpeza_bloqueia_pedidos_com_503(m):
    m.levar_ate_limpeza()
    m.inserir(10.00)
    assert_erro(m.pedir(1), COD_INDISPONIVEL)
    assert m.saldo() == pytest.approx(10.00)          # nada debitado


def test_rn07_aguardando_limpeza_ainda_permite_inserir_credito_e_pedir_troco(m):
    m.levar_ate_limpeza()
    assert m.inserir(5.00) == pytest.approx(5.00)
    assert m.troco().corpo["valor_devolvido"] == pytest.approx(5.00)


def test_rn07_fluxo_completo_manutencao_limpeza_e_volta_a_pronta(m):
    m.levar_ate_limpeza()
    m.entrar_manutencao()
    assert m.limpar().status == 200
    assert m.preparos() == 0
    m.sair_manutencao()
    assert m.estado() == "PRONTA"
    m.inserir(10.00)
    assert m.pedir(1).status == 201


def test_rn07_limpeza_zera_o_contador_proximo_bloqueio_so_apos_mais_30(m):
    m.levar_ate_limpeza()
    m.entrar_manutencao()
    m.limpar()
    m.sair_manutencao()
    m.reabastecer_tudo()
    m.comprar_varios(29)
    assert m.estado() == "PRONTA"                     # se o contador não zerasse, já bloquearia
    m.comprar(1)
    assert m.estado() == "AGUARDANDO_LIMPEZA"


def test_rn07_limpeza_fora_de_manutencao_e_recusada(m):
    assert_regra_violada(m.limpar())
    assert m.estado() == "PRONTA"


def test_rn07_limpeza_fora_de_manutencao_nao_zera_contador(m):
    m.levar_ate_limpeza()
    assert_regra_violada(m.limpar())
    assert m.estado() == "AGUARDANDO_LIMPEZA"
    assert m.preparos() == 30


# ------------------------------------------------------------ RN08: manutenção
def test_rn08_entrar_em_manutencao_a_partir_de_pronta(m):
    m.entrar_manutencao()
    assert m.estado() == "MANUTENCAO"


def test_rn08_entrar_em_manutencao_a_partir_de_aguardando_limpeza(m):
    m.levar_ate_limpeza()
    m.entrar_manutencao()
    assert m.estado() == "MANUTENCAO"


def test_rn08_nao_entra_em_manutencao_com_maquina_preparando(m):
    m.inserir(10.00)
    m.pedir(4)
    assert_regra_violada(m.tentar_entrar_manutencao())
    assert m.estado() == "PREPARANDO"


def test_rn08_nao_entra_em_manutencao_se_ja_estiver_em_manutencao(m):
    m.entrar_manutencao()
    assert_regra_violada(m.tentar_entrar_manutencao())
    assert m.estado() == "MANUTENCAO"


def test_rn08_sair_da_manutencao_volta_a_pronta(m):
    m.entrar_manutencao()
    m.sair_manutencao()
    assert m.estado() == "PRONTA"


def test_rn08_sair_quando_nao_esta_em_manutencao_e_recusado(m):
    assert_regra_violada(m.tentar_sair_manutencao())
    assert m.estado() == "PRONTA"


def test_rn08_sair_da_manutencao_sem_limpar_volta_a_aguardando_limpeza(m):
    m.levar_ate_limpeza()
    m.entrar_manutencao()
    m.sair_manutencao()
    assert m.estado() == "AGUARDANDO_LIMPEZA"


def test_rn08_manutencao_bloqueia_pedidos_com_503_mesmo_sem_credito(m):
    m.entrar_manutencao()
    assert_erro(m.pedir(1), COD_INDISPONIVEL)         # estado é checado antes do crédito
    m.inserir(10.00)
    assert_erro(m.pedir(1), COD_INDISPONIVEL)
    assert m.saldo() == pytest.approx(10.00)


def test_rn08_manutencao_nao_consome_estoque_nem_altera_credito(m):
    m.inserir(5.00)
    m.entrar_manutencao()
    m.sair_manutencao()
    assert m.saldo() == pytest.approx(5.00)
    assert m.nivel("agua") == 2000


def test_rn08_limpeza_registrada_em_manutencao_sem_pendencia_e_aceita(m):
    m.entrar_manutencao()
    assert m.limpar().status == 200
    m.sair_manutencao()
    assert m.estado() == "PRONTA"


def test_rn08_rota_alternativa_de_limpeza_tambem_funciona(m):
    m.entrar_manutencao()
    assert m.post("/operador/manutencao/limpeza", auth=True).status == 200
