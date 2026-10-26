# API Docs

See Details on URL: `http://localhost:8000/docs`
## 1. User APIs

| Method | Endpoint | Description | Status Codes |
|---|---|---|---|
| POST | `/api/auth/register` | Register an account | 201, 409, 422 |
| POST | `/api/auth/login` | Log in | 200, 401, 422 |
| GET | `/api/users/me` | Get the current account | 200, 401 |
| GET | `/api/buyers/me` | Get own buyer profile | 200, 401, 403, 404 |
| PUT | `/api/buyers/me` | Save own buyer address | 200, 401, 403, 404, 422 |
| GET | `/api/sellers/me` | Get own seller profile | 200, 401, 403, 404 |
| PUT | `/api/sellers/me` | Save own seller profile | 200, 401, 403, 404, 422 |

### User Status Codes:

| Code | Meaning |
|---|---|
| 200 OK | Request successful |
| 201 Created | Account created |
| 401 Unauthorized | Invalid credentials, or missing/invalid/expired token |
| 403 Forbidden | Account role does not allow access |
| 404 Not Found | Profile or referenced address not found |
| 409 Conflict | Username or email already registered |
| 422 Validation Error | Invalid request data |
