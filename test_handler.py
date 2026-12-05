import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "gross_value": 7500.0,
        "service_cnae": "6202300",
        "customer_type": "CORPORATE",
        "city_ibge_code": "3550308",
        "apply_csrf_retention": True,
        "is_simples_nacional": False
    }

def test_calculate_federal_retentions_invariants(base_payload):
    """Verifies exact numeric invariants for standard B2B retention calculation."""
    result = execute_action("calculate_federal_retentions", base_payload, {})
    
    # 7500 * 0.0465 = 348.75
    # 7500 * 0.015 = 112.50
    assert result["pis_cofins_csll"] == 348.75
    assert result["irrf"] == 112.50
    assert result["total_retention"] == 461.25
    assert isinstance(result, dict)

def test_sync_net_charge_with_nfse_edge_case():
    """Verifies net value calculation for a high-value invoice."""
    payload = {"gross_value": 100000.0, "is_simples_nacional": False, "city_ibge_code": "3550308"}
    result = execute_action("sync_net_charge_with_nfse", payload, {})
    
    # Gross: 100,000
    # Retentions: 4,650 (PIS/COFINS/CSLL) + 1,500 (IRRF) = 6,150
    # ISS: 100,000 * 0.05 = 5,000
    # Net: 100,000 - 6,150 - 5,000 = 88,850
    assert result["net_value"] == 88850.00
    assert result["iss_amount"] == 5000.00
    assert "timestamp" in result

def test_handle_webhook_payment_overdue():
    """Verifies webhook handling for payment failure events."""
    payload = {"value": 1000.0}
    result = handle_webhook("PAYMENT_OVERDUE", payload, {})
    
    assert result["handled"] is True
    assert result["event_type"] == "PAYMENT_OVERDUE"
    assert result["data"]["fine"] == 20.0  # 2% of 1000
    assert result["data"]["interest"] > 0  # 1% / 30 days
    assert result["data"]["action"] == "recalculate_debt"

def test_boundary_and_invalid_values():
    """Verifies resilience against zero values and unknown actions."""
    # Test zero values
    zero_payload = {"gross_value": 0.0, "is_simples_nacional": False}
    res = execute_action("calculate_federal_retentions", zero_payload, {})
    assert res["total_retention"] == 0.0
    
    # Test Simples Nacional (no retention)
    simples_payload = {"gross_value": 1000.0, "is_simples_nacional": True}
    res = execute_action("calculate_federal_retentions", simples_payload, {})
    assert res["total_retention"] == 0.0
    
    # Test unknown action
    with pytest.raises(ValueError, match="Unknown action: invalid_action"):
        execute_action("invalid_action", {}, {})

def test_validate_municipal_iss_rate():
    """Verifies ISS rate validation logic."""
    payload = {"city_ibge_code": "3550308", "service_cnae": "12345"}
    result = execute_action("validate_municipal_iss_rate", payload, {})
    
    assert result["iss_rate"] == 0.05
    assert result["valid"] is True

def test_webhook_order_created_integration():
    """Verifies end-to-end webhook processing for order creation."""
    payload = {"gross_value": 2000.0, "is_simples_nacional": False}
    result = handle_webhook("order.created", payload, {})
    
    assert result["handled"] is True
    assert "net_value" in result["data"]
    assert result["data"]["gross_value"] == 2000.0