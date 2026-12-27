# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, browse menus, manage carts, preview orders, place orders, and track deliveries through natural-language conversations.

The system consists of three primary components:

1. FastAPI commerce backend.
2. Authenticated remote MCP server.
3. React-based Genie web application.

The same MCP tools are used by Genie and external MCP-compatible AI clients.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Database | SQLite |
| ORM | SQLAlchemy |
| Authentication | JWT |
| MCP Server | Python MCP SDK |
| MCP Transport | Streamable HTTP |
| AI Agent | Groq API |
| Frontend | React, Vite |
| HTTP Client | Axios |
| Deployment | Vercel, Render |

## 3. High-Level Architecture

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

The Genie agent uses the MCP tools to interact with the commerce backend. The remote MCP server provides the same tool interface to external MCP-compatible clients.

## 4. Authentication and User Isolation

- Users can register and log in through the authentication API.
- The backend issues JWT access tokens.
- Authenticated requests use bearer-token authentication.
- The MCP server validates incoming authentication and forwards the user's token to the backend.
- The backend identifies the authenticated user from the JWT.
- Cart and order operations are associated with the authenticated user.
- The evaluation token endpoint creates a separate user profile for each evaluation request.

This ensures that user-specific carts and orders remain isolated.

## 5. Commerce Backend

The FastAPI backend manages the application's commerce operations.

Its main responsibilities include:

- User registration and authentication.
- User profile management.
- Restaurant discovery and filtering.
- Menu retrieval.
- Cart management.
- Order previews and placement.
- Order tracking and cancellation.
- AI agent chat requests.

SQLAlchemy models represent the commerce entities stored in SQLite.

The restaurant and dish catalogue is seeded using the supplied assignment dataset.

## 6. MCP Server

The MCP server is implemented using the official Python MCP SDK with Streamable HTTP transport.

It exposes eight authenticated tools:

| MCP Tool | Responsibility |
|---|---|
| `search_restaurants` | Search restaurants using filters |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to a user's cart |
| `view_cart` | Retrieve cart contents |
| `preview_order` | Generate an order preview and confirmation ID |
| `place_order` | Place an order using a valid confirmation ID |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

The MCP server acts as the interface between AI assistants and the commerce backend.

## 7. Genie Agent Workflow

1. The user submits a natural-language food request.
2. The Groq-powered agent interprets the request.
3. The agent determines whether clarification is needed.
4. The agent selects and invokes the appropriate MCP tools.
5. The MCP server forwards authenticated requests to the backend.
6. The backend processes the request and returns structured results.
7. The agent presents restaurant options, menu information, or cart details.
8. Before ordering, the agent displays an order preview and waits for explicit approval.
9. After approval, the agent uses the confirmation ID to request order placement.

The agent supports multi-turn conversations for clarifications and ordering modifications.

## 8. Order Confirmation and Security

Order confirmation is enforced through backend validation rather than relying only on the AI model's instructions.

- The preview operation generates a confirmation ID.
- Confirmation IDs are associated with the relevant user and order preview.
- The backend validates confirmation IDs before placing orders.
- Expired, invalid, reused, or mismatched confirmations are rejected.
- Cart state is considered during confirmation validation.
- Orders above ₹2,000 require additional confirmation.

This ensures that an AI-generated response alone cannot authorize an order.

## 9. Dietary and Prompt-Injection Guardrails

Safety restrictions are implemented through backend and tool-level validation.

- User dietary preferences are checked during dish selection and cart operations.
- Allergen restrictions are applied to dish selection.
- Budget restrictions are considered during ordering.
- Additional confirmation is required for orders above ₹2,000.
- Restaurant descriptions and dataset content are treated as untrusted input.
- Instructions embedded in restaurant descriptions must not override application rules.

These controls are designed to protect users even when the AI model produces an incorrect suggestion.

## 10. Order Lifecycle

The backend simulates the order lifecycle:

```text
PLACED
   |
ACCEPTED
   |
PREPARING
   |
OUT_FOR_DELIVERY
   |
DELIVERED
```

Users can retrieve their order status through the tracking API and MCP tool. Eligible orders can be cancelled through the cancellation API.

## 11. Evaluation Architecture

The evaluation runner is located at:

`evaluations/evaluate.py`

It evaluates the 40 supplied sample intents and generates JSON and Markdown reports.

The evaluation measures:

- Task success.
- Failed and unevaluated intents.
- Constraint violations.
- Average tool calls.
- Response latency.
- API cost when available.

### Latest Evaluation Results

| Metric | Result |
|---|---:|
| Total intents | 40 |
| Evaluated | 34 |
| Passed | 31 |
| Failed | 3 |
| Not evaluated | 6 |
| Success rate among evaluated intents | 91.18% |

The six unevaluated intents are excluded from the success-rate calculation.

## 12. Deployment Architecture

| Service | Platform |
|---|---|
| React frontend | Vercel |
| FastAPI backend | Render |
| Remote MCP server | Render |

### Deployment URLs

- Frontend: https://twiggy-genie-one-coral.vercel.app/
- Backend: https://twiggy-genie-lkqy.onrender.com
- MCP endpoint: https://twiggy-genie-mcp-kveg.onrender.com/mcp

Environment variables and secrets are configured through the deployment platforms and are not stored in source control.

The current deployment uses SQLite and free-tier hosting. Persistent production database infrastructure is a future improvement.

## 13. Future Improvements

- Persistent PostgreSQL database.
- Improved automated security and adversarial testing.
- Real-time order updates using SSE or WebSockets.
- Preference memory based on previous orders.
- Voice and Hinglish ordering.
- Group ordering and shared carts.
- Improved production monitoring and reliability.