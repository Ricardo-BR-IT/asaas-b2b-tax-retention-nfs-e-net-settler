# Asaas B2B Tax Retention & NFS-e Net Settler (ASAAS)

Automates the calculation of federal retentions (PIS, COFINS, CSLL, IRRF) and municipal ISS for B2B invoices, dynamically adjusting Asaas charge values to match net receivables while ensuring NFS-e compliance.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/asaas/asaas-b2b-tax-retention-nfs-e-net-settler
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/asaas/asaas-b2b-tax-retention-nfs-e-net-settler/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/asaas/asaas-b2b-tax-retention-nfs-e-net-settler`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/asaas-b2b-tax-retention-nfs-e-net-settler/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
