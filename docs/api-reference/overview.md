# API Reference

Auto-generated FastAPI documentation is available at `http://127.0.0.1:8000/docs` when the server is running.
This section provides a structured overview of all endpoints.

## 📊 Base URL

All API endpoints prefix with `/api`

| Environment | Base URL |
|-------------|----------|
| **Development** | `http://127.0.0.1:8000/api` |
| **Production** | `https://your-domain.com/api` |

## 🏓 Health Check

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/health` | Simple health check |

### Example

```bash
curl http://127.0.0.1:8000/api/health
```

### Response

```json
{
  "status": "ok",
  "service": "OAM API",
  "version": "0.1.0"
}
```

---

## 📋 Blueprints

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/blueprints/` | List all blueprints |
| **POST** | `/api/blueprints/` | Create new blueprint |
| **GET** | `/api/blueprints/{id}` | Get blueprint by ID |
| **PUT** | `/api/blueprints/{id}` | Update blueprint |
| **DELETE** | `/api/blueprints/{id}` | Delete blueprint |

### List Blueprints

```bash
curl http://127.0.0.1:8000/api/blueprints/
```

### Create Blueprint

```bash
curl -X POST http://127.0.0.1:8000/api/blueprints/ \
  -H "Content-Type: application/json" \
  -d '{"blueprint_id": "bp_001", "bp_name": "My Blueprint", "category": "weapons", "subcategory": "missiles", "craft_type": "missile", "output_item_name": "missile", "quality_min": 500.0, "quality_max": 800.0, "craft_time_seconds": 30.0, "ilg_label": "Weapons/Missiles"}'
```

### Get Blueprint

```bash
curl http://127.0.0.1:8000/api/blueprints/1
```

### Update Blueprint

```bash
curl -X PUT http://127.0.0.1:8000/api/blueprints/1 \
  -H "Content-Type: application/json" \
  -d '{"quality_min": 600.0}'
```

### Delete Blueprint

```bash
curl -X DELETE http://127.0.0.1:8000/api/blueprints/1
```

---

## 🔧 Crafting

| Method | Endpoint | Description |
|--------|----------|-------------|
| **POST** | `/api/crafting/quality` | Calculate quality score |
| **POST** | `/api/crafting/result` | Get crafting result |

### Calculate Quality

```bash
curl -X POST http://127.0.0.1:8000/api/crafting/quality \
  -H "Content-Type: application/json" \
  -d '{"blueprint_id": 1, "type": "missile", "amount": 1.0, "count": 1, "quality_selector": 750.0}'
```

### Get Crafting Result

```bash
curl -X POST http://127.0.0.1:8000/api/crafting/result \
  -H "Content-Type: application/json" \
  -d '{"blueprint_id": 1, "type": "missile", "amount": 1.0, "count": 1, "quality_selector": 750.0}'
```

---

## 📦 Warehouse

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/warehouse/` | List warehouse inventory |

### Example

```bash
curl http://127.0.0.1:8000/api/warehouse/
```

---

## ⚓ Hangar

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/hangar/` | List fleet vessels |

### Example

```bash
curl http://127.0.0.1:8000/api/hangar/
```

---

## 📊 Data Models

| Model | Endpoint | Description |
|-------|----------|-------------|
| **BlueprintBase** | N/A | Base fields for blueprint |
| **BlueprintCreate** | `/api/blueprints/` | Fields for creating |
| **BlueprintUpdate** | `/api/blueprints/{id}` | Fields for updating |
| **BlueprintResponse** | All blueprint endpoints | Full blueprint with ID |
| **QualityCalculation** | `/api/crafting/quality` | Quality calculation result |
| **ResourceRequirement** | `/api/crafting/*` | Crafting resource params |
| **CraftingResult** | `/api/crafting/result` | Crafting operation result |

---

## 🔐 Authentication

Authentication endpoints are now implemented with three-tier auth support (User via Google OAuth, Admin via internal OS account, RSI via Google OAuth or Username/Password).

| Method | Endpoint | Description |
|--------|----------|-------------|
| **GET** | `/api/auth/status` | Check current authentication status across all tiers |
| **GET** | `/api/auth/google/login` | Redirect user to Google OAuth consent screen |
| **GET** | `/api/auth/google/callback` | Handle Google OAuth callback, store session, redirect to frontend |
| **GET** | `/api/auth/rsi/login` | Redirect user to RSI OAuth via Google consent screen |
| **GET** | `/api/auth/rsi/callback` | Handle RSI OAuth callback, store session with `auth_tier='rsi'`, redirect to frontend |
| **POST** | `/api/auth/local_admin/login` | Authenticate with local admin account |
| **POST** | `/api/auth/rsi/login` (body) | Authenticate with RSI username/password |
| **POST** | `/api/auth/rsi/logout` | Clear RSI session |
| **GET** | `/api/auth/config/google-credentials` | Get masked Google OAuth client credentials |
| **POST** | `/api/auth/config/google-credentials` | Store Google OAuth client credentials in vault |
| **POST** | `/api/auth/config/rsi-credentials` | Store RSI credentials in vault |
| **GET** | `/api/auth/rsi/hangar` | Get RSI pledge hangar data |

### Example: Initiate Google OAuth Login

```bash
# Redirects browser to Google OAuth consent screen
curl -sv http://127.0.0.1:8000/api/auth/google/login
```

### Example: Check Auth Status

```bash
curl http://127.0.0.1:8000/api/auth/status
```

### Example: Store Google OAuth Credentials

```bash
curl -X POST http://127.0.0.1:8000/api/auth/config/google-credentials \
  -H "Content-Type: application/json" \
  -d '{"client_id": "your-client-id.apps.googleusercontent.com", "client_secret": "your-client-secret"}'
```

### Example: Local Admin Login

```bash
curl -X POST http://127.0.0.1:8000/api/auth/local_admin/login \
  -H "Content-Type: application/json" \
  -d '{"username": "OAMadmin", "password": "0AM@dm1n"}'
```

### Authentication Flow (User Perspective)

```
1. User clicks "Sign In" in Header → login popup opens
2. User selects "Google OAuth" or "RSI Login"
3. Browser redirects to backend: /api/auth/google/login (or /rsi/login)
4. Backend redirects to Google OAuth consent screen
5. User selects Google account, grants permission
6. Google redirects back to backend: /api/auth/google/callback?code=XXX
7. Backend exchanges code for tokens, fetches user profile
8. Backend redirects to frontend: /auth/callback?auth_tier=google&user=...
9. Frontend parses auth data, stores session in localStorage
10. User is logged in with their auth tier
```

### Auth Tiers

| Tier | Login Method | Access Level |
|------|-------------|--------------|
| **User** | Google OAuth | User-level access to features |
| **Admin** | Internal OS account (`OAMadmin` / `0AM@dm1n`) | Full admin access, settings management, user permissions |
| **RSI** | Google OAuth OR Username/Password | RSI account linking, pledge/hangar data |

---

---

## 📚 OpenAPI/Swagger

When the server is running, visit:

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

Both provide interactive API exploration, parameter validation, and example requests/responses.
