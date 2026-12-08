import pytest
from decimal import Decimal

from fastapi.testclient import TestClient

from src.endpoints import endpoints
from src.main import app
from src.negocio.estados.manutencao import Manutencao
from src.negocio.estados.preparando import Preparando
from src.negocio.estados.pronta import Pronta
from src.negocio.erros import MaquinaOcupada
from src.negocio.servicos.servicos import CafeService


client = TestClient(app)


def test_status_probe():
    with TestClient(app) as lifespan_client:
        response = lifespan_client.get("/status")
    assert response.status_code == 200
    assert "estado" in response.json()


def test_operator_login_returns_bearer_without_echoing_credentials(monkeypatch):
    monkeypatch.setattr(endpoints, "OPERATOR_USERNAME", "staff")
    monkeypatch.setattr(endpoints, "OPERATOR_PASSWORD", "test-password")
    app.state.operator_token = "opaque-test-token"

    response = client.post(
        "/operador/login",
        json={"usuario": "staff", "senha": "test-password"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "access_token": "opaque-test-token",
        "token_type": "bearer",
    }
    assert "test-password" not in response.text


def test_invalid_login_payload_does_not_echo_password(monkeypatch):
    monkeypatch.setattr(endpoints, "OPERATOR_USERNAME", "staff")
    monkeypatch.setattr(endpoints, "OPERATOR_PASSWORD", "test-password")

    response = client.post(
        "/operador/login",
        json={"usuario": "staff", "senha": {"secret": "test-password"}},
    )

    assert response.status_code == 422
    assert "test-password" not in response.text


def test_operator_route_rejects_missing_bearer():
    response = client.post("/operador/manutencao/entrar")
    assert response.status_code == 401


def test_order_rejects_sugar_outside_supported_range():
    response = client.post(
        "/pedidos", json={"produto_id": 1, "quantidade_acucar": 4}
    )
    assert response.status_code == 422


def test_state_pattern_blocks_second_order_during_preparation():
    with pytest.raises(MaquinaOcupada):
        Preparando().criar_pedido()

    Pronta().criar_pedido()


def test_maintenance_exit_preserves_required_cleaning():
    assert Manutencao().sair_manutencao(limpeza_pendente=True) == "AGUARDANDO_LIMPEZA"
    assert Manutencao().sair_manutencao(limpeza_pendente=False) == "PRONTA"


def test_order_consumption_accounts_for_selected_sugar_and_cup():
    requirements = CafeService(None)._requisitos(
        {
            "agua_ml": 30,
            "cafe_g": 8,
            "leite_ml": 0,
            "chocolate_g": 0,
        },
        2,
    )
    assert requirements == {
        "agua": 30,
        "cafe": 8,
        "leite": 0,
        "chocolate": 0,
        "acucar": 10,
        "copos": 1,
    }


def test_price_rejects_values_that_do_not_fit_decimal_column():
    service = CafeService(None)
    with pytest.raises(ValueError):
        service.alterar_preco(1, Decimal("100000000.00"))


def test_price_rejects_more_than_two_decimal_places():
    service = CafeService(None)
    with pytest.raises(ValueError):
        service.alterar_preco(1, Decimal("5.001"))
