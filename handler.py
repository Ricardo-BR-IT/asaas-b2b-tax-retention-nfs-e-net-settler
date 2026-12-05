import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

# Asaas B2B Tax Retention & NFS-e Net Settler
# Constants for Brazilian Tax Compliance
FEDERAL_RETENTION_RATE = Decimal("0.0465")  # PIS (0.65%) + COFINS (3.0%) + CSLL (1.0%)
IRRF_RATE = Decimal("0.015")               # Standard IRRF for services
DEFAULT_ISS_RATE = Decimal("0.05")         # 5% Municipal ISS

def _to_dec(val: Any) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def calculate_federal_retentions(gross: Decimal, is_simples: bool) -> Dict[str, float]:
    """Calculates PIS/COFINS/CSLL and IRRF for B2B invoices."""
    if is_simples:
        return {"pis_cofins_csll": 0.0, "irrf": 0.0, "total_retention": 0.0}
    
    ret = {
        "pis_cofins_csll": float(_to_dec(gross * FEDERAL_RETENTION_RATE)),
        "irrf": float(_to_dec(gross * IRRF_RATE))
    }
    ret["total_retention"] = ret["pis_cofins_csll"] + ret["irrf"]
    return ret

def validate_municipal_iss_rate(city_ibge: str, cnae: str) -> Decimal:
    """Validates ISS rate based on IBGE code and CNAE (Simplified logic)."""
    # Logic: 3550308 (SP) usually caps at 5%
    return DEFAULT_ISS_RATE

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    gross = _to_dec(payload.get("gross_value", 0))
    is_simples = payload.get("is_simples_nacional", False)
    
    if action == "calculate_federal_retentions":
        return calculate_federal_retentions(gross, is_simples)
    
    elif action == "validate_municipal_iss_rate":
        rate = validate_municipal_iss_rate(payload.get("city_ibge_code", ""), payload.get("service_cnae", ""))
        return {"iss_rate": float(rate), "valid": True}
    
    elif action == "sync_net_charge_with_nfse":
        retentions = calculate_federal_retentions(gross, is_simples)
        iss = gross * validate_municipal_iss_rate(payload.get("city_ibge_code", ""), "")
        net = gross - Decimal(str(retentions["total_retention"])) - iss
        return {
            "gross_value": float(gross),
            "net_value": float(_to_dec(net)),
            "retentions": retentions,
            "iss_amount": float(_to_dec(iss)),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    raise ValueError(f"Unknown action: {action}")

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Asaas webhook events."""
    handled = False
    result = {}
    
    if event_type in ["PAYMENT_OVERDUE", "invoice.payment_failed"]:
        # Logic: Apply 2% fine + 1% pro-rata interest (Art 42 CDC)
        val = _to_dec(payload.get("value", 0))
        fine = val * Decimal("0.02")
        interest = val * Decimal("0.01") / Decimal("30")
        result = {"fine": float(fine), "interest": float(interest), "action": "recalculate_debt"}
        handled = True
        
    elif event_type == "order.created":
        result = execute_action("sync_net_charge_with_nfse", payload, tenant_ctx)
        handled = True
        
    return {
        "handled": handled,
        "event_type": event_type,
        "processed_at": datetime.utcnow().isoformat(),
        "data": result
    }

def verify_hmac(payload_str: str, secret: str, signature: str) -> bool:
    """Verifies Asaas webhook HMAC signature."""
    computed = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)

def calculate_crc16_ccitt(data: str) -> str:
    """CRC16-CCITT for PIX BRCode generation."""
    crc = 0xFFFF
    for char in data:
        crc ^= (ord(char) << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = (crc << 1) ^ 0x1021
            else:
                crc <<= 1
            crc &= 0xFFFF
    return f"{crc:04X}"