# Test Documentation

## Evaluation Test Access

Twiggy Genie provides an evaluation token endpoint to create isolated test users.

**Endpoint:** `POST /api/eval/token`

**Base URL:** `https://twiggy-genie-lkqy.onrender.com`

### Generate a Test Token

Run this PowerShell command:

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
Write-Output $token
```

Each successful request generates a fresh evaluation user and JWT token.

Use the returned token as:

```http
Authorization: Bearer YOUR_TOKEN
```

Do not commit generated tokens or credentials to the repository.

## Evaluation Results

| Metric | Result |
|---|---:|
| Total sample intents | 40 |
| Evaluated intents | 34 |
| Passed | 31 |
| Failed | 3 |
| Not evaluated | 6 |
| Success rate (evaluated intents) | 91.18% |

## Automated Tests

- Backend test suite: 1 passed.
- Frontend production build: successful.
- Frontend lint: 0 errors, 1 warning.

## Manual Verification

The following workflows were manually checked:

- Restaurant search and dietary filtering.
- Budget-based restaurant discovery.
- Adding items to the cart.
- Viewing cart contents.
- Order preview and delivery-address clarification.
- Explicit approval protection before order placement.

Order placement, tracking, cancellation, and complete cross-user isolation have not all been independently verified manually.