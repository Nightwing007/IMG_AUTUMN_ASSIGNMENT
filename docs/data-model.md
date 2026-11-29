# Data model

Each service has its own Postgres database. Columns named `*_member_id` are plain UUIDs that point at a Member owned by Identity. They are never foreign keys. Foreign keys only exist inside one service's database.

All ids are `uuid` unless noted, all timestamps are `timestamptz`.

## Identity

```mermaid
erDiagram
    members ||--o{ platform_role_grants : has
    members ||--o| password_credentials : has
    members ||--o{ sessions : has
    members ||--o{ personal_access_tokens : owns

    members {
        uuid id PK
        text display_name
        text email UK
        text avatar_url
        text enrolment_number
        text channeli_user_id UK
        boolean is_bot
        enum status
        timestamptz created_at
        timestamptz updated_at
    }
    platform_role_grants {
        uuid member_id FK
        enum role
        uuid granted_by_member_id
        timestamptz granted_at
    }
    password_credentials {
        uuid member_id PK
        text password_hash
        timestamptz email_verified_at
    }
    email_otps {
        uuid id PK
        text email
        text code_hash
        enum purpose
        timestamptz expires_at
        timestamptz consumed_at
        int attempt_count
    }
    sessions {
        uuid id PK
        uuid member_id FK
        text refresh_token_hash
        text user_agent
        timestamptz expires_at
        timestamptz revoked_at
    }
    personal_access_tokens {
        uuid id PK
        uuid member_id FK
        text name
        text token_prefix
        text token_hash
        text_array scopes
        timestamptz expires_at
        timestamptz last_used_at
        timestamptz revoked_at
        timestamptz created_at
    }
    outbox_events {
        uuid id PK
        text event_type
        jsonb payload
        text correlation_id
        timestamptz created_at
        timestamptz published_at
    }
```

### members

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| display_name | text | not null |
| email | text | not null, unique |
| avatar_url | text | nullable |
| enrolment_number | text | nullable |
| channeli_user_id | text | nullable, unique |
| is_bot | boolean | default false, true for agent identities |
| status | enum `active`, `deactivated`, `graduated` | default `active` |
| created_at, updated_at | timestamptz | not null |

### platform_role_grants

| Column | Type | Notes |
|---|---|---|
| member_id | uuid | FK to members.id |
| role | enum `admin` | only Admin is platform-wide |
| granted_by_member_id | uuid | FK to members.id, null for the first seeded admin |
| granted_at | timestamptz | not null |

Primary key is `(member_id, role)`.

### password_credentials

| Column | Type | Notes |
|---|---|---|
| member_id | uuid | PK and FK to members.id |
| password_hash | text | bcrypt |
| email_verified_at | timestamptz | null until the OTP is verified |

### email_otps

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| email | text | not null |
| code_hash | text | the code itself is never stored |
| purpose | enum `signup`, `login`, `reset` | |
| expires_at | timestamptz | not null |
| consumed_at | timestamptz | nullable |
| attempt_count | int | default 0, locks the code after too many wrong tries |

Index on `(email, purpose, expires_at)`.

### sessions

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| member_id | uuid | FK to members.id |
| refresh_token_hash | text | unique |
| user_agent | text | nullable |
| expires_at | timestamptz | not null |
| revoked_at | timestamptz | nullable |

### personal_access_tokens

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| member_id | uuid | FK to members.id, a bot member for agent tokens |
| name | text | label shown in settings |
| token_prefix | text | first characters, shown so a token can be recognised |
| token_hash | text | unique, SHA-256 of the full token |
| scopes | text[] | `tasks:read`, `tasks:write` |
| expires_at | timestamptz | not null |
| last_used_at | timestamptz | nullable |
| revoked_at | timestamptz | nullable |
| created_at | timestamptz | not null |

Index on `member_id`.

### outbox_events

Same shape in Identity and Tracker.

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK, becomes the event's `event_id` |
| event_type | text | routing key, for example `member.updated` |
| payload | jsonb | |
| correlation_id | text | nullable |
| created_at | timestamptz | not null |
| published_at | timestamptz | null until the relay has published it |

Partial index on `created_at` where `published_at is null`.

## Tracker

```mermaid
erDiagram
    projects ||--o{ project_members : has
    projects ||--o{ milestones : has
    projects ||--o{ labels : has
    projects ||--o{ tasks : has
    milestones |o--o{ tasks : groups
    tasks ||--o{ task_labels : tagged
    labels ||--o{ task_labels : used
    tasks ||--o{ subtasks : has
    tasks ||--o{ task_dependencies : blocks
    tasks ||--o{ handoffs : has
    tasks ||--o{ comments : has
    comments ||--o{ comment_mentions : has
    tasks ||--o{ pull_request_links : has
    pull_request_links ||--o{ check_runs : has
    pull_request_links ||--o{ agent_reviews : has
    tasks ||--o{ approvals : has
    tasks ||--o{ activity_entries : has

    projects {
        uuid id PK
        text key UK
        text name
        text description
        text github_repo_full_name
        uuid lead_member_id
        enum status
        int next_task_number
        timestamptz created_at
        timestamptz updated_at
    }
    project_members {
        uuid project_id FK
        uuid member_id
        enum role
        timestamptz joined_at
    }
    milestones {
        uuid id PK
        uuid project_id FK
        text name
        date due_date
        enum status
    }
    labels {
        uuid id PK
        uuid project_id FK
        text name
        text color
    }
    tasks {
        uuid id PK
        uuid project_id FK
        int number
        text title
        text description_markdown
        text acceptance_criteria_markdown
        enum state
        enum priority
        enum type
        uuid assignee_member_id
        uuid reviewer_member_id
        uuid milestone_id FK
        date due_date
        int estimate_points
        boolean needs_reassignment
        uuid created_by_member_id
        timestamptz created_at
        timestamptz updated_at
    }
    task_labels {
        uuid task_id FK
        uuid label_id FK
    }
    subtasks {
        uuid id PK
        uuid task_id FK
        text title
        boolean is_done
        int position
    }
    task_dependencies {
        uuid blocking_task_id FK
        uuid blocked_task_id FK
    }
    handoffs {
        uuid id PK
        uuid task_id FK
        uuid from_member_id
        uuid to_member_id
        text note
        timestamptz created_at
    }
    comments {
        uuid id PK
        uuid task_id FK
        uuid author_member_id
        text body_markdown
        enum visibility
        timestamptz created_at
        timestamptz edited_at
    }
    comment_mentions {
        uuid comment_id FK
        uuid member_id
    }
    pull_request_links {
        uuid id PK
        uuid task_id FK
        text repo_full_name
        int pr_number
        text url
        text branch_name
        text head_sha
        enum state
        timestamptz linked_at
    }
    check_runs {
        uuid id PK
        uuid pull_request_link_id FK
        text name
        text conclusion
        text details_url
        timestamptz completed_at
    }
    agent_reviews {
        uuid id PK
        uuid pull_request_link_id FK
        text summary_markdown
        int notes_count
        text review_url
        uuid agent_run_id
        timestamptz created_at
    }
    approvals {
        uuid id PK
        uuid task_id FK
        uuid mentor_member_id
        enum decision
        text note
        timestamptz decided_at
    }
    activity_entries {
        uuid id PK
        uuid task_id FK
        uuid actor_member_id
        text kind
        jsonb payload
        text link_url
        timestamptz created_at
    }
    member_cache {
        uuid member_id PK
        text display_name
        text avatar_url
        text status
        timestamptz updated_at
    }
    processed_events {
        uuid event_id PK
        timestamptz processed_at
    }
    outbox_events {
        uuid id PK
        text event_type
        jsonb payload
        text correlation_id
        timestamptz created_at
        timestamptz published_at
    }
```

`member_cache`, `processed_events` and `outbox_events` are not connected to the other tables. Cross-service columns (`lead_member_id`, `member_id`, `assignee_member_id` and the other `*_member_id` columns) are plain UUIDs.

### projects

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| key | text | unique, uppercase letters, 2 to 6 characters, for example `CHK` |
| name | text | not null |
| description | text | |
| github_repo_full_name | text | for example `img-iitr/chakra`, nullable |
| lead_member_id | uuid | not null, reference to Identity |
| status | enum `active`, `archived` | default `active` |
| next_task_number | int | default 1, incremented in the same transaction that creates a task |
| created_at, updated_at | timestamptz | |

### project_members

| Column | Type | Notes |
|---|---|---|
| project_id | uuid | FK to projects.id |
| member_id | uuid | reference to Identity |
| role | enum `mentor`, `developer` | |
| joined_at | timestamptz | |

Primary key `(project_id, member_id, role)`. Index on `member_id` for "my projects".

### milestones

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| project_id | uuid | FK |
| name | text | |
| due_date | date | nullable |
| status | enum `open`, `closed` | |

### labels

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| project_id | uuid | FK |
| name | text | |
| color | text | hex |

Unique `(project_id, name)`.

### tasks

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| project_id | uuid | FK |
| number | int | per-project counter, key is `<project key>-<number>` |
| title | text | not null |
| description_markdown | text | |
| acceptance_criteria_markdown | text | read by the review agent |
| state | enum `backlog`, `todo`, `in_progress`, `in_review`, `blocked`, `done`, `cancelled` | default `backlog` |
| priority | enum `urgent`, `high`, `medium`, `low` | default `medium` |
| type | enum `feature`, `bug`, `chore`, `docs` | |
| assignee_member_id | uuid | nullable, reference |
| reviewer_member_id | uuid | nullable, reference |
| milestone_id | uuid | nullable FK to milestones.id |
| due_date | date | nullable |
| estimate_points | int | nullable |
| needs_reassignment | boolean | default false, set when the assignee is deactivated |
| created_by_member_id | uuid | reference |
| created_at, updated_at | timestamptz | |

Unique `(project_id, number)`. Indexes on `(project_id, state)`, `assignee_member_id`, `due_date`.

### task_labels

| Column | Type | Notes |
|---|---|---|
| task_id | uuid | FK |
| label_id | uuid | FK |

Primary key `(task_id, label_id)`.

### subtasks

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| title | text | |
| is_done | boolean | default false |
| position | int | order in the checklist |

### task_dependencies

| Column | Type | Notes |
|---|---|---|
| blocking_task_id | uuid | FK to tasks.id |
| blocked_task_id | uuid | FK to tasks.id |

Primary key is both columns, with a check that they differ.

### handoffs

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| from_member_id | uuid | the mentor, reference |
| to_member_id | uuid | the developer, reference |
| note | text | |
| created_at | timestamptz | |

### comments

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| author_member_id | uuid | reference, a bot member for agent comments |
| body_markdown | text | |
| visibility | enum `public`, `internal` | internal ones are hidden from developers' views of other people's comments |
| created_at | timestamptz | |
| edited_at | timestamptz | nullable |

### comment_mentions

| Column | Type | Notes |
|---|---|---|
| comment_id | uuid | FK |
| member_id | uuid | reference |

Primary key is both columns.

### pull_request_links

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| repo_full_name | text | |
| pr_number | int | |
| url | text | |
| branch_name | text | |
| head_sha | text | updated on each push |
| state | enum `draft`, `open`, `merged`, `closed` | |
| linked_at | timestamptz | |

Unique `(repo_full_name, pr_number)`.

### check_runs

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| pull_request_link_id | uuid | FK |
| name | text | for example `ci` |
| conclusion | text | `success`, `failure`, ... as GitHub reports it |
| details_url | text | |
| completed_at | timestamptz | |

### agent_reviews

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| pull_request_link_id | uuid | FK |
| summary_markdown | text | |
| notes_count | int | number of inline notes |
| review_url | text | link to the GitHub review |
| agent_run_id | uuid | points at a row in the agents service log store, not a foreign key |
| created_at | timestamptz | |

### approvals

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| mentor_member_id | uuid | reference |
| decision | enum `approved`, `changes_requested` | |
| note | text | |
| decided_at | timestamptz | |

### activity_entries

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| task_id | uuid | FK |
| actor_member_id | uuid | nullable for system entries such as CI results |
| kind | text | `state_changed`, `handoff`, `pull_request_linked`, `check_completed`, `agent_review`, `approved`, `needs_reassignment`, ... |
| payload | jsonb | kind-specific details |
| link_url | text | nullable |
| created_at | timestamptz | |

Index on `(task_id, created_at)`.

### member_cache

Same shape in Tracker and Chat.

| Column | Type | Notes |
|---|---|---|
| member_id | uuid | PK |
| display_name | text | |
| avatar_url | text | nullable |
| status | text | `active`, `deactivated`, `graduated` |
| updated_at | timestamptz | the event's `occurred_at`, older events are ignored |

### processed_events

Same shape in Tracker and Chat.

| Column | Type | Notes |
|---|---|---|
| event_id | uuid | PK, the envelope's `event_id` |
| processed_at | timestamptz | |

### outbox_events

Same as the Identity table.

## Chat

```mermaid
erDiagram
    channels ||--o{ channel_members : has
    channels ||--o{ messages : has
    messages ||--o{ message_mentions : has
    messages ||--o{ message_task_references : has

    channels {
        uuid id PK
        enum kind
        uuid project_id
        text task_key
        text title
        timestamptz created_at
    }
    channel_members {
        uuid channel_id FK
        uuid member_id
        uuid last_read_message_id
        timestamptz joined_at
    }
    messages {
        uuid id PK
        uuid channel_id FK
        uuid author_member_id
        text body_markdown
        timestamptz created_at
        timestamptz edited_at
        timestamptz deleted_at
    }
    message_mentions {
        uuid message_id FK
        uuid member_id
    }
    message_task_references {
        uuid message_id FK
        text task_key
    }
    member_cache {
        uuid member_id PK
        text display_name
        text avatar_url
        text status
        timestamptz updated_at
    }
    processed_events {
        uuid event_id PK
        timestamptz processed_at
    }
```

### channels

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| kind | enum `project`, `task`, `direct` | |
| project_id | uuid | nullable, reference to a Tracker project, not a foreign key |
| task_key | text | nullable, for example `CHK-142` |
| title | text | nullable for direct channels |
| created_at | timestamptz | |

Unique `project_id` where kind is `project`, unique `task_key` where kind is `task`.

### channel_members

| Column | Type | Notes |
|---|---|---|
| channel_id | uuid | FK |
| member_id | uuid | reference |
| last_read_message_id | uuid | nullable, unread count is the number of newer messages |
| joined_at | timestamptz | |

Primary key `(channel_id, member_id)`. For project channels the rows are derived from `project.member_added` and `project.member_removed` events.

### messages

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK, time-ordered (uuid v7) so it sorts by creation |
| channel_id | uuid | FK |
| author_member_id | uuid | reference |
| body_markdown | text | |
| created_at | timestamptz | |
| edited_at | timestamptz | nullable |
| deleted_at | timestamptz | nullable, soft delete |

Index on `(channel_id, id)`.

### message_mentions

| Column | Type | Notes |
|---|---|---|
| message_id | uuid | FK |
| member_id | uuid | reference |

### message_task_references

| Column | Type | Notes |
|---|---|---|
| message_id | uuid | FK |
| task_key | text | parsed from the body, for example `CHK-142` |

### member_cache and processed_events

Same as in Tracker.

Presence (who is online) and typing indicators are held in memory by the SignalR hub and are not persisted. They are lost on restart, which is fine because clients reconnect and announce themselves again.

## Agents

This service only keeps an operational log.

```mermaid
erDiagram
    agent_runs ||--o{ agent_tool_calls : has

    agent_runs {
        uuid id PK
        enum agent_kind
        text trigger
        text correlation_id
        uuid project_id
        text task_key
        uuid bot_member_id
        text status
        timestamptz started_at
        timestamptz finished_at
        text input_summary
        text output_summary
        text error
    }
    agent_tool_calls {
        uuid id PK
        uuid agent_run_id FK
        text tool_name
        jsonb arguments
        jsonb result
        int duration_ms
        text error
        timestamptz called_at
    }
```

### agent_runs

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| agent_kind | enum `triage`, `review`, `standup`, `nudge` | |
| trigger | text | event type, `cron` or `github_action` |
| correlation_id | text | the id carried from the request or event that started the run |
| project_id | uuid | nullable, reference |
| task_key | text | nullable |
| bot_member_id | uuid | reference to the bot identity the run used |
| status | text | `running`, `succeeded`, `failed` |
| started_at, finished_at | timestamptz | |
| input_summary, output_summary | text | short, not the full prompt |
| error | text | nullable |

Index on `correlation_id`.

### agent_tool_calls

| Column | Type | Notes |
|---|---|---|
| id | uuid | PK |
| agent_run_id | uuid | FK to agent_runs.id |
| tool_name | text | |
| arguments | jsonb | |
| result | jsonb | |
| duration_ms | int | |
| error | text | nullable |
| called_at | timestamptz | |

## Gateway

The gateway is stateless and has no database. JWKS keys are cached in memory.
