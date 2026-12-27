# Twiggy Genie — Order Food from Any AI Assistant via MCP

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, browse menus, manage carts, preview orders, place orders, and track deliveries through a natural-language AI assistant.

The project combines a FastAPI commerce backend, an authenticated remote MCP server, and a React-based Genie chat interface.

## Architecture

- **Backend:** FastAPI, SQLAlchemy, SQLite, JWT authentication.
- **MCP Server:** Python MCP SDK with Streamable HTTP transport.
- **AI Agent:** Groq API with function/tool calling.
- **Frontend:** React, Vite, Axios, Lucide React.
- **Database:** SQLite.
- **Dataset:** 120 restaurants, 3,000 dishes, and 40 sample intents.

## Project Structure

```text
twiggy-genie/
├── backend/
│   └── app/
│       ├── models/
│       ├── routers/
│       ├── schemas/
│       ├── services/
│       └── seed/
├── mcp-server/
│   └── server.py
├── frontend/
│   └── src/
├── evaluations/
│   ├── evaluate.py
│   ├── evaluation_report.json
│   ├── evaluation_report.md
│   └── evaluation_progress.json
├── tests/
├── .gitignore
└── README.md
```

## Core Features

### Authentication and User Isolation

- User signup and login using JWT authentication.
- Evaluation token endpoint for creating isolated test users.
- User profiles include city, delivery address, dietary preferences, allergens, and default budget.
- Carts and orders are associated with authenticated users.

### Restaurant and Menu Discovery

- Search restaurants by city and cuisine.
- Filter by rating, price, dietary preference, and estimated delivery time.
- Browse restaurant menus.
- Search for specific dishes.

### Commerce and Order Management

- Add and remove cart items.
- View cart contents.
- Preview orders before placing them.
- Place orders using validated confirmation IDs.
- Track order status.
- Cancel eligible orders.
- Simulated order lifecycle:

  `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`

### AI Genie

- Natural-language food ordering.
- Multi-turn conversation support.
- MCP tool calling.
- Visible tool execution trace in the frontend.
- Cart information displayed alongside the chat.
- Requests clarification when required.
- Requires explicit user approval before placing orders.

### Security and Guardrails

- Authentication on MCP requests.
- Per-user data isolation.
- Backend-enforced dietary and allergen restrictions.
- Additional confirmation for orders above ₹2,000.
- Confirmation IDs validated for ownership, expiry, cart state, and reuse.
- Restaurant descriptions and dataset content treated as untrusted data, not system instructions.

## MCP Tools

The remote MCP server exposes eight authenticated tools:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

**MCP endpoint (local development):**

`http://127.0.0.1:8001/mcp`

- Transport: Streamable HTTP
- Authentication: Bearer token

## Dataset

The supplied dataset contains:

| Resource | Count |
|---|---:|
| Restaurants | 120 |
| Dishes | 3,000 |
| Sample intents | 40 |
| Cities | 6 |

The dataset is stored in `backend/app/seed/`.

## Configuration

Create `backend/.env` with the following settings:

```env
APP_NAME=Twiggy Genie
APP_ENV=development
SECRET_KEY=your-strong-secret-key
DATABASE_URL=sqlite:///./twiggy_genie.db
ACCESS_TOKEN_EXPIRE_MINUTES=1440
CONFIRMATION_EXPIRE_MINUTES=5
GROQ_API_KEY=your-groq-api-key
GROQ_MODEL=openai/gpt-oss-120b
```

Do not commit `.env`, API keys, JWT tokens, or other secrets.

## Running the Project

After completing dependency installation, start the three services in separate terminals.

### 1. Backend

```powershell
cd C:\Users\mrtre\twiggy-genie\backend
..\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

- Backend: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs

### 2. MCP Server

```powershell
cd C:\Users\mrtre\twiggy-genie\mcp-server
..\venv\Scripts\Activate.ps1
python server.py
```

MCP endpoint: http://127.0.0.1:8001/mcp

### 3. Frontend

```powershell
cd C:\Users\mrtre\twiggy-genie\frontend
npm run dev
```

Frontend: http://localhost:5173

## Evaluation Token API

**Endpoint:**

`POST /api/eval/token`

Example request:

```json
{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Pune",
  "budget": 500
}
```

Example response:

```json
{
  "token": "<JWT_TOKEN>"
}
```

The returned token authenticates the user for backend and MCP operations. Each evaluation token creates a separate user profile.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/signup` | Register |
| POST | `/api/auth/login` | Login |
| POST | `/api/eval/token` | Create evaluation user |
| GET | `/api/users/me` | Get profile |
| PATCH | `/api/users/me` | Update profile |
| GET | `/api/restaurants` | Search restaurants |
| GET | `/api/restaurants/{restaurant_id}/menu` | Get menu |
| GET | `/api/cart` | View cart |
| POST | `/api/cart/items` | Add cart item |
| DELETE | `/api/cart/items/{dish_id}` | Remove cart item |
| POST | `/api/orders/preview` | Preview order |
| POST | `/api/orders` | Place order |
| GET | `/api/orders` | List orders |
| GET | `/api/orders/{order_id}` | Track order |
| POST | `/api/orders/{order_id}/cancel` | Cancel order |
| POST | `/api/agent/chat` | Genie chat |

## Evaluation

The evaluation runner is:

`evaluations/evaluate.py`

Run from the project root:

```powershell
python evaluations\evaluate.py
```

The runner supports all 40 supplied sample intents.

Generated reports:

- `evaluations/evaluation_report.json`
- `evaluations/evaluation_report.md`
- `evaluations/evaluation_progress.json`

### Final Evaluation Results

| Result | Count |
|---|---:|
| Total sample intents | 40 |
| Passed | 31 |
| Failed | 3 |
| Not evaluated | 6 |
| Definitively evaluated | 34 |

**Success rate among definitively evaluated intents: 91.18%.**

The six unevaluated intents lacked sufficient required evidence and are not counted as successful. Failed and unevaluated cases remain separately identified in the reports.

The evaluation measures intent success, failures, tool calls, and response latency. API cost is reported as unavailable when usage information cannot be retrieved.

## Verification

The following validation checks were performed:

```powershell
python -m compileall -q .\backend .\mcp-server
python -m pytest .\backend -q
```

Frontend validation:

```powershell
cd frontend
npm run build
npm run lint
```

**Validation results:**

- Python compilation: Passed.
- Backend tests: 1 passed.
- Frontend production build: Passed.
- ESLint: 0 errors and 1 non-blocking React Hook dependency warning.

The main ordering workflow was also manually tested:

- Vegetarian dish discovery.
- Dish price and budget filtering.
- Adding an item to the cart.
- Generating an order preview.
- Explicit approval protection.
- Confirmation-token ownership, expiry, and reuse checks.

No real order was placed during manual verification.

Verified dataset counts:

- 120 restaurants.
- 3,000 dishes.
- 40 sample intents.
- No invalid restaurant references.
- No invalid dish references.

## Current Limitations

- AI responses depend on Groq API availability and request quotas.
- Evaluation results can be affected by AI provider availability.
- SQLite is currently used for local development.
- Order delivery progression is simulated rather than connected to a real delivery service.
- Production deployment requires secure environment variables, HTTPS, and production database configuration.

## Future Improvements

- Production deployment.
- Persistent database deployment.
- Real-time order updates.
- Improved evaluation coverage and performance.
- Voice and Hinglish ordering support.