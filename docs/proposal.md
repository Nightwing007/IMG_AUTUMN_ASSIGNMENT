# IMG Forge proposal

## Features

### Authentication and Authorization

- [ ] Sign in with Channel i (Omniport OAuth 2.0) as the primary login
- [ ] Email and password sign up with OTP email verification, for members without a Channel i account
- [ ] Identity issues a signed internal token (RS256 JWT) carrying member id, admin flag, bot flag and scopes
- [ ] Every service verifies that token itself using the public keys from Identity's JWKS
- [ ] Roles: Admin is platform-wide, Mentor and Developer are held per project, one person can hold several
- [ ] Each service does its own object-level checks (Tracker against `project_members`, Chat against `channel_members`)

### Projects and Membership

- [ ] Projects with a key (CHK, NB), description, linked GitHub repository, lead and status (active, archived)
- [ ] Members join a project as mentor or developer, any number of each
- [ ] Milestones with a due date that group tasks

### Tasks

- [ ] Sidebar with one folder per project (board, list, members)
- [ ] Task fields: state, priority, type, labels, assignee, reviewer, due date, estimate, sub-task checklist, dependencies, key like CHK-142
- [ ] Handoff from mentor to developer with a note, recorded and notified
- [ ] Board view with drag and drop, list view, "My Tasks", filters by state, priority, assignee, label, due date
- [ ] Markdown comments with @mentions, public and internal visibility
- [ ] Activity timeline that records every change, each entry with a link

### Chat

- [ ] Project rooms, task threads and direct messages
- [ ] Real-time messages, typing indicators, presence and unread counts over WebSockets
- [ ] Author names and avatars come from the Member cache, no members table
- [ ] @mentions and task keys (CHK-142) that link to the task

### GitHub Review Pipeline

- [ ] Pull request is linked to a task by the key in its title or branch name
- [ ] Moving a task to In Review marks the pull request ready through the GitHub App
- [ ] GitHub Actions runs CI, then a Claude review job that fetches acceptance criteria from Forge
- [ ] Webhooks bring the CI result and the agent review back onto the task timeline
- [ ] Mentor approval in Forge moves the task to Done, the agent never approves or merges

### MCP Server

- [ ] Remote MCP server over Streamable HTTP using the official SDK
- [ ] Personal Access Tokens with scopes and expiry, stored hashed and revocable
- [ ] Read tools: list_projects, list_tasks, my_tasks, get_task, search
- [ ] Write tools: create_task, update_task, add_comment, handoff
- [ ] Prompt: review_task
- [ ] Setup page showing the `claude mcp add` command with the mentor's token

### Agents

- [ ] Triage: classify a new task and post an internal comment with suggestions
- [ ] Review: runs in GitHub Actions against the acceptance criteria, never approves
- [ ] Standup: daily per-project summary
- [ ] Nudge: stale, overdue and blocked tasks
- [ ] Every agent run and tool call is logged

### Service Communication

- [ ] Browser talks to the gateway (REST) and to Chat (WebSocket) only
- [ ] gRPC between services using the shared contracts
- [ ] Events on RabbitMQ for facts (member.updated, task.handed_off, ...)
- [ ] Correlation id on every request, carried through gateway, services, events and agent runs

## Brownie features planned

- [ ] Email notifications, including deadline reminders as a scheduled job
- [ ] Message to Task, turn a chat message into a task with the thread as context (Chat's `CreateChannelFromMessage` RPC is reserved for the related thread handling)
- [ ] Semantic search with pgvector over tasks and chat

Stretch, only if time is left:

- [ ] Another service, another stack (most likely a notifications service, which would also carry the email work)

## Service map

```mermaid
flowchart LR
    Browser[Browser SPA]
    GitHub[GitHub App and Actions]
    ClaudeCode[Claude Code]

    Gateway[Gateway - Node/TS]
    Identity[Identity - Ruby]
    Tracker[Tracker - Python]
    Chat[Chat - C#]
    Agents[Agents and MCP - Node/TS]

    IdentityDb[(identity-db)]
    TrackerDb[(tracker-db)]
    ChatDb[(chat-db)]
    AgentsDb[(agents-db)]

    Broker{{RabbitMQ forge.events}}

    Browser -- REST --> Gateway
    Browser -- WebSocket --> Chat
    GitHub -- webhooks --> Gateway
    GitHub -- review-context --> Gateway
    ClaudeCode -- MCP over HTTP --> Agents

    Gateway <-- gRPC --> Identity
    Gateway <-- gRPC --> Tracker
    Gateway <-- gRPC --> Chat
    Gateway <-- gRPC --> Agents
    Agents -- gRPC --> Tracker
    Agents -- gRPC --> Identity
    Tracker -- gRPC --> Identity
    Tracker -- gRPC --> Chat

    Identity <--> Broker
    Tracker <--> Broker
    Chat <--> Broker
    Agents <--> Broker

    Identity --- IdentityDb
    Tracker --- TrackerDb
    Chat --- ChatDb
    Agents --- AgentsDb
```

The gateway has no database. The agents database only holds run logs.

## Why these languages

- Ruby for Identity: ActiveRecord and the bcrypt and jwt gems make a small, boring auth service quick to write. It is the service I am least likely to change often, so a smaller ecosystem is fine.
- Python for Tracker: it has the most domain logic, and SQLAlchemy 2 with Alembic is the migration and query tooling I trust most for a relational schema. githubkit handles the GitHub App.
- C# for Chat: SignalR gives WebSockets, groups, reconnects and a typed JavaScript client without writing a protocol by hand.
- TypeScript for Agents and Gateway: the MCP SDK and the Anthropic SDK are first-class in TypeScript, and the gateway and agents can share small utilities such as the gRPC client setup. That means two services are in the same language, which I accept since the assignment asks for four.
- React for the web app because of the ecosystem for drag and drop, command palettes and SignalR.

## The Kernel Problem

**1. One owner.** Members, the Role catalogue and the platform-wide Admin grant live only in Identity. Tracker, Chat, Gateway and Agents have no `members` table. The word "member" appears in other services only as a `*_member_id` column or as a row in a cache.

**2. One contract, many languages.** `Member` is defined once in `contracts/proto/forge/identity/v1/member.proto`. Ruby, Python, C# and TypeScript each generate their own types from it. Nothing else is shared between services, not code and not a database.

**3. Referenced, not embedded.** A task's assignee, a comment's author, a message's author and a project's lead are plain UUID columns (`assignee_member_id`, `author_member_id`, `lead_member_id`). They are never foreign keys, because the row they point at is in another database. To display a name, Tracker and Chat each keep a small `member_cache(member_id, display_name, avatar_url, status, updated_at)` fed by `member.*` events. Inside Tracker, projects, tasks, comments and so on use ordinary foreign keys.

**4. Consistent everywhere.** Identity writes `member.created`, `member.updated` and `member.deactivated` to its outbox in the same transaction as the change, and a relay publishes them. Consumers keep `processed_events(event_id)` so a redelivered event is ignored. On `member.deactivated` Tracker sets `needs_reassignment = true` on that member's open tasks, adds a timeline entry and notifies the project mentors. It never reassigns on its own, because a person decides the assignee. Chat marks the cached member as deactivated so their name can show as such.

**5. Composed at the edge.** The gateway builds the task screen: the task from Tracker, the assignee's name from the Tracker cache (already returned with the task), and live presence from Chat's `GetPresence`. If Chat is down the gateway still returns the task, just without presence.

If Identity is stopped, Tracker and Chat keep serving cached names, and the gateway keeps verifying JWTs locally with the JWKS it cached. Only login, token refresh and member search stop working.

### Where roles live

The spec says Mentor and Developer are per project, and that per-project membership is where authorization lives. So the roles are split between two services:

- Identity owns the Role catalogue, the platform-wide Admin grant (`platform_role_grants`), credentials, OTPs, sessions and personal access tokens. Bot members (`is_bot`) for agents use the same token table with narrow scopes.
- Tracker owns the per-project Mentor and Developer grants in `project_members`. A person can have both rows in the same project.
- The internal JWT carries `member_id`, `is_admin`, `is_bot` and `scopes`. It does not list project roles, because they change often and would make tokens stale. Tracker checks `project_members` on each request. Chat derives its `channel_members` from `project.member_added` and `project.member_removed` events and checks that.
