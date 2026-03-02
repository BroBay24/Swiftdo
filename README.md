# Odoo AI Backend (FastAPI)

Template backend production-ready (modular) untuk:
- OTP login via email (passwordless chat flow)
- Redis untuk OTP + session
- Odoo JSON-RPC integration
- Session berbasis platform identifier (`whatsapp` / `telegram`)

## 1) Setup cepat

```bash
cd /home/bayfr/Documents/AiAgents-Odoo
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit file `.env` sesuai environment Anda.

## 2) Jalankan API

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Dokumentasi Swagger: `http://localhost:8000/docs`

## 3) Endpoint

### POST `/auth/request-otp`
Request body:
```json
{
  "platform": "whatsapp",
  "identifier": "6281234567890",
  "email": "user@example.com"
}
```

### POST `/auth/verify-otp`
Request body:
```json
{
  "platform": "whatsapp",
  "identifier": "6281234567890",
  "email": "user@example.com",
  "otp": "123456"
}
```

### POST `/chat` (protected)
Headers:
- `X-Platform: whatsapp`
- `X-Identifier: 6281234567890`
- `Authorization: Bearer <access_token>`

Body:
```json
{
  "message": "Halo AI"
}
```

## 4) Catatan keamanan

- OTP disimpan sebagai hash HMAC, bukan plaintext.
- OTP memiliki masa berlaku (`OTP_EXPIRY_SECONDS`).
- Ada limit percobaan validasi (`OTP_MAX_ATTEMPTS`).
- Ada cooldown request OTP (`OTP_REQUEST_COOLDOWN_SECONDS`).
- Session terikat ke `platform + identifier`, dengan TTL (`SESSION_TTL_SECONDS`).

## 5) Integrasi email OTP

Saat ini template **belum mengirim email nyata**. OTP akan muncul sebagai `debug_otp` ketika `DEBUG=true` untuk memudahkan testing.
Untuk production, integrasikan provider email di `app/services/otp_service.py` pada method `request_otp`.
