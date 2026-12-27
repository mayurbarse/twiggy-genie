# Twiggy Genie — Order Food from Any AI Assistant via MCP

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, browse menus, manage carts, preview orders, place orders, and track deliveries through a natural-language AI assistant.

The project combines a FastAPI commerce backend, an authenticated remote MCP server, and a React-based Genie chat interface. The same MCP tools power both the web-based AI agent and external MCP-compatible clients.

## Live Demo

- **Frontend:** https://twiggy-genie-one-coral.vercel.app/
- **Backend API:** https://twiggy-genie-lkqy.onrender.com
- **Remote MCP Endpoint:** https://twiggy-genie-mcp-kveg.onrender.com/mcp
- **GitHub Repository:** https://github.com/mayurbarse/twiggy-genie

The frontend is deployed on Vercel, while the backend and MCP server are deployed on Render.

## Architecture

- **Backend:** FastAPI, SQLAlchemy, SQLite, JWT authentication.
- **MCP Server:** Python MCP SDK with authenticated Streamable HTTP transport.
- **AI Agent:** Groq API with function/tool calling.
- **Frontend:** React, Vite, Axios, Lucide React.
- **Database:** SQLite.
- **Dataset:** 120 restaurants, 3,000 dishes, and 40 sample intents.

### System Architecture

```text
                 User
                   |
          React Genie Frontend
                   |
             FastAPI Backend
                   |
          Groq-powered AI Agent
                   |
          Authenticated MCP Client
                   |
          Remote MCP Server
             (8 MCP Tools)
                   |
             FastAPI APIs
                   |
              SQLite DB
```

The Genie agent uses the same authenticated MCP tools exposed to external MCP clients. The MCP server forwards requests to the commerce backend while preserving the authenticated user's identity.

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
├── README.md
└── ARCHITECTURE.md
```

## Core Features

### 1. Authentication and User Isolation

- User signup and login using JWT authentication.
- Evaluation token endpoint for creating isolated test users.
- User profiles include city, delivery address, dietary preferences, allergens, and default budget.
- Carts and orders are associated with authenticated users.
- MCP requests require bearer-token authentication.

### 2. Restaurant and Menu Discovery

- Search restaurants by city and cuisine.
- Filter by rating, price, dietary preference, and estimated delivery time.
- Browse restaurant menus.
- Search for specific dishes.
- Support for vegetarian and other dietary preferences.

### 3. Commerce and Order Management

- Add and remove cart items.
- View cart contents.
- Preview orders before placing them.
- Place orders using validated confirmation IDs.
- Track order status.
- Cancel eligible orders.
- Simulated order lifecycle:

  `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`

### 4. AI Genie

- Natural-language food ordering.
- Multi-turn conversation support.
- MCP tool calling.
- Tool execution information displayed in the frontend.
- Cart information displayed alongside the chat.
- Requests clarification when required.
- Shows an order preview and requires explicit user approval before placing orders.

### 5. Security and Guardrails

- Authentication on MCP requests.
- Per-user data isolation.
- Backend-enforced dietary and allergen restrictions.
- Additional confirmation for orders above ₹2,000.
- Confirmation IDs validated for ownership, expiry, cart state, and reuse.
- Restaurant descriptions and dataset content treated as untrusted data rather than system instructions.

## MCP Server

The remote MCP server exposes eight authenticated tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Search restaurants using available filters |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to the user's cart |
| `view_cart` | Retrieve current cart contents |
| `preview_order` | Generate an order preview and confirmation ID |
| `place_order` | Place an order using a valid confirmation ID |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

**Remote MCP endpoint:**

`https://twiggy-genie-mcp-kveg.onrender.com/mcp`

**Local development endpoint:**

`http://127.0.0.1:8001/mcp`

- Transport: Streamable HTTP.
- Authentication: Bearer token.
- Each authenticated request is associated with its user's identity.

### MCP Authentication

Obtain an evaluation token using the `/api/eval/token` endpoint described below.

Use the returned JWT as the bearer token when connecting to the MCP server:

```text
Authorization: Bearer <JWT_TOKEN>
```

The MCP server uses this token to authenticate requests and forward them to the backend.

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

## Running the Project Locally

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

The evaluation token endpoint creates a fresh user with the supplied dietary and location profile.

**Endpoint:**

`POST /api/eval/token`

**Request body:**

```json
{
  "diet": "veg",
  "allergens": ["peanuts"],
  "city": "Pune",
  "budget": 500
}
```

Supported diet values:

- `veg`
- `jain`
- `eggetarian`
- `nonveg`

**Example PowerShell request:**

```powershell
$body = @{
    diet = "veg"
    allergens = @("peanuts")
    city = "Mumbai"
    budget = 500
} | ConvertTo-Json

$response = Invoke-RestMethod `
    -Uri "https://twiggy-genie-lkqy.onrender.com/api/eval/token" `
    -Method Post `
    -ContentType "application/json" `
    -Body $body

$token = $response.token
```

**Example response:**

```json
{
  "token": "<JWT_TOKEN>"
}
```

Each successful evaluation-token request creates a separate user profile. The returned token can be used for authenticated backend and MCP operations.

Keep the token private and do not commit it to the repository.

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

Run it from the project root:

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
| Evaluated | 34 |
| Passed | 31 |
| Failed | 3 |
| Not evaluated | 6 |

**Success rate among evaluated intents: 91.18%.**

The success rate is calculated using the 34 definitively evaluated intents. The six unevaluated intents are not counted as successful.

Failed and unevaluated cases remain separately identified in the generated reports.

The evaluation measures task success, constraint violations, tool calls, and response latency. API cost is reported as unavailable when usage information cannot be retrieved.

### Evaluation Limitations

- Three evaluated intents failed.
- Six intents were not evaluated because sufficient evidence was unavailable.
- The evaluation results do not guarantee that every adversarial or hidden test scenario will pass.
- Results may vary depending on AI provider availability and response behavior.

## Verification

The following validation checks were performed:

### Backend

```powershell
python -m compileall -q .\backend .\mcp-server
python -m pytest .\backend -q
```

### Frontend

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

### Manual Testing

The main ordering workflow was manually tested:

- Vegetarian restaurant and dish discovery.
- Dish price and budget filtering.
- Adding an item to the cart.
- Viewing cart contents.
- Generating an order preview.
- Delivery-address clarification.
- Explicit approval protection before order placement.

No real order was placed during manual verification.

The project also includes checks for confirmation ownership, expiry, cart state, and reuse in its implementation; these should be distinguished from independently verified test cases.

### Dataset Validation

Verified dataset counts:

- 120 restaurants.
- 3,000 dishes.
- 40 sample intents.
- No invalid restaurant references.
- No invalid dish references.

## Deployment Notes and Limitations

- The frontend is deployed on Vercel.
- The backend and remote MCP server are deployed on Render.
- Render free-tier services may spin down after inactivity, causing initial requests to take longer.
- SQLite is used for the current implementation. Free-tier deployment storage should not be treated as persistent production storage.
- Order delivery progression is simulated rather than connected to a real delivery service.
- AI responses depend on Groq API availability and request quotas.
- A production-grade deployment would require persistent database infrastructure, secure environment configuration, monitoring, and appropriate backup policies.

## Future Improvements

- Persistent database deployment using PostgreSQL.
- Improved evaluation coverage and performance.
- Stronger automated adversarial testing.
- Real-time order updates using SSE or WebSockets.
- Preference memory based on past orders.
- Voice and Hinglish ordering support.
- Group ordering and shared carts.
- Improved production monitoring and reliability.

## License

This project was developed as an engineering assignment demonstrating commerce APIs, authenticated MCP integrations, AI-assisted ordering, and backend-enforced safety controls.