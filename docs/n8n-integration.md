# n8n Critical Ticket Integration

FactoryAI optionally emits a `ticket.created` webhook after a critical maintenance ticket has been committed. n8n is an external consumer, not part of core ticket correctness.

## Event flow

```text
critical ticket commit -> FastAPI BackgroundTask -> POST N8N_WEBHOOK_URL -> Webhook -> IF priority == critical -> demo notification response
```

The current application emits only critical tickets. The workflow repeats the critical filter as a defense-in-depth condition.

Example payload:

```json
{
  "event": "ticket.created",
  "ticket": {
    "id": "uuid",
    "title": "Motor overheating",
    "description": "Inspect motor",
    "status": "open",
    "priority": "critical",
    "machine_id": "uuid",
    "created_at": "2026-09-06T12:00:00+00:00"
  },
  "machine": {
    "id": "uuid",
    "machine_code": "M-102",
    "name": "CNC Mill 02"
  }
}
```

## Setup

Set the backend-only environment variable:

```env
N8N_WEBHOOK_URL=http://localhost:5678/webhook/factoryai-events
N8N_WEBHOOK_TIMEOUT_SECONDS=5
```

Import [critical-ticket-notification.json](../n8n/critical-ticket-notification.json) into n8n and activate the workflow. The final node returns a visible demo notification response; no Slack, Telegram, email, or n8n credentials are embedded in the repository.

## Failure behavior

If `N8N_WEBHOOK_URL` is blank, no network call is made. If n8n is down, times out, has an invalid URL, or returns 4xx/5xx, FactoryAI logs a warning and the already-created ticket remains successful. The webhook runs after the database commit in a FastAPI background task.
