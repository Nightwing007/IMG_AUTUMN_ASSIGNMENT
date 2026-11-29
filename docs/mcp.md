# MCP server

The MCP server is part of the agents service. It is for mentors and admins. Developers cannot use it: the PAT's member must be a mentor of at least one project or an admin, and every tool call is checked against the member's real permissions in Tracker.

## Transport

Streamable HTTP, served by the agents service at `/mcp` on port 3001 (the gateway forwards `/mcp` in a deployed setup). It uses `@modelcontextprotocol/sdk`.

## Authentication

Personal Access Tokens, created on the settings page through the gateway (`CreatePersonalAccessToken`).

- Sent as `Authorization: Bearer <PAT>`.
- Stored hashed in Identity with a prefix, scopes, expiry, `last_used_at` and `revoked_at`.
- On each request the agents service calls `ValidatePersonalAccessToken`. If it is expired, revoked or unknown the request gets 401.
- Scopes: `tasks:read` allows the read tools, `tasks:write` allows the write tools.
- The calls to Tracker are made as that member, so a mentor only sees and changes projects they mentor.

## Setup

```
claude mcp add --transport http forge https://<host>/mcp --header "Authorization: Bearer <PAT>"
```

The settings page shows this command with the token filled in, plus the same thing as a config snippet:

```json
{
  "mcpServers": {
    "forge": {
      "type": "http",
      "url": "https://<host>/mcp",
      "headers": { "Authorization": "Bearer <PAT>" }
    }
  }
}
```

## Read tools (need `tasks:read`)

Task summary shape used below: `{ key, title, state, priority, type, assignee: { member_id, display_name } | null, due_date, labels: string[] }`.

| Tool | Input | Output |
|---|---|---|
| list_projects | none | `{ projects: [{ key, name, status, lead: { member_id, display_name } }] }` |
| list_tasks | `project_key?: string`, `state?: string`, `assignee?: string` (member id or `me`), `label?: string` | `{ tasks: [task summary] }` |
| my_tasks | `state?: string` | `{ tasks: [task summary] }` |
| get_task | `task_key: string` (required) | `{ task, comments: [...], timeline: [...], pull_request: { url, state, checks: [...], agent_review } \| null }` |
| search | `query: string` (required), `project_key?: string` | `{ tasks: [task summary] }` |

`state` is one of `backlog`, `todo`, `in_progress`, `in_review`, `blocked`, `done`, `cancelled`. Internal comments are included in `get_task` because the caller is a mentor or admin.

## Write tools (need `tasks:write`)

| Tool | Input | Output |
|---|---|---|
| create_task | `project_key: string` (required), `title: string` (required), `description?: string`, `acceptance_criteria?: string`, `type?: string`, `priority?: string`, `labels?: string[]`, `due_date?: string` (ISO date) | `{ task }` with the new key |
| update_task | `task_key: string` (required), `state?: string`, `priority?: string`, `assignee?: string` (member id), `labels?: string[]` | `{ task }` |
| add_comment | `task_key: string` (required), `body: string` (required), `visibility: "public" \| "internal"` (required) | `{ comment_id, created_at }` |
| handoff | `task_key: string` (required), `assignee: string` (member id, required), `note: string` (required) | `{ task }` |

`update_task` with `assignee` is the same as a handoff with an empty note, so `handoff` is the tool to use when giving work to someone. Setting `labels` replaces the task's label set.

## Prompt

| Prompt | Arguments | What it returns |
|---|---|---|
| review_task | `task_key: string` (required) | A message that contains the task, its acceptance criteria, the linked pull request with check results and the agent review, so an assistant can reason about it. The authoritative review runs on GitHub, not here. |
