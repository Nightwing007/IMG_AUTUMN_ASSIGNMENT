# Contracts

Everything shared between services is in `contracts/proto/forge/`. The Member contract comes first because every other contract refers to it.

## The Member contract

From `identity/v1/member.proto`:

```proto
enum MemberStatus {
  MEMBER_STATUS_UNSPECIFIED = 0;
  MEMBER_STATUS_ACTIVE = 1;
  MEMBER_STATUS_DEACTIVATED = 2;
  MEMBER_STATUS_GRADUATED = 3;
}

enum PlatformRole {
  PLATFORM_ROLE_UNSPECIFIED = 0;
  PLATFORM_ROLE_ADMIN = 1;
}

message Member {
  string id = 1;
  string display_name = 2;
  string email = 3;
  string avatar_url = 4;
  string enrolment_number = 5;
  bool is_bot = 6;
  MemberStatus status = 7;
  repeated PlatformRole platform_roles = 8;
  google.protobuf.Timestamp created_at = 9;
  google.protobuf.Timestamp updated_at = 10;
}
```

Mentor and Developer are not in this message. They are per-project and live in Tracker's `project_members`.

### Who consumes Member and how

| Service | How it uses Member |
|---|---|
| Tracker | Reference: stores `*_member_id` columns. Cache: `member_cache` with name, avatar and status. Event: `member.created`, `member.updated`, `member.deactivated` keep the cache current, and `member.deactivated` flags open tasks. Calls `GetMember` over gRPC only to check that a member exists before adding them to a project or assigning a task. |
| Chat | Reference: `author_member_id`, `member_id` columns. Cache: `member_cache` for author names and avatars. Event: `member.*` keeps it current. |
| Gateway | gRPC call: `GetMember`, `BatchGetMembers`, `SearchMembers` and the auth RPCs. JWT claims: verifies the internal token locally and reads `member_id`, `is_admin`, `is_bot`, `scopes` from it. |
| Agents | gRPC call: acts as a bot member. Uses `ValidatePersonalAccessToken` to turn a mentor's PAT into a member and scopes, and `IssueBotToken` to get tokens for its own bots. |

## Internal token

Identity signs a JWT with RS256. Claims:

| Claim | Meaning |
|---|---|
| sub | member id |
| is_admin | true if the member holds the platform Admin grant |
| is_bot | true for agent identities |
| scopes | list of scopes, for example `tasks:read` (empty for normal user sessions, which are not scope-limited) |
| iat, exp | issued at and expiry, access tokens last 15 minutes |
| jti | token id |

Public keys come from `GetSigningKeys`. Services cache them and verify tokens without calling Identity. gRPC calls carry the token in the `authorization` metadata key.

## gRPC services

The first column says who calls the RPC. "Gateway" means it is called on behalf of a browser user.

### identity.v1.IdentityService

| RPC | Request to response | Called by |
|---|---|---|
| GetMember | member_id to Member | Tracker, Gateway, Agents |
| BatchGetMembers | member_ids to list of Member | Gateway |
| SearchMembers | query, page to list of Member | Gateway (member pickers) |
| UpdateMember | member_id, display_name, avatar_url to Member | Gateway |
| DeactivateMember | member_id, status (deactivated or graduated) to Member | Gateway (admin only) |
| SetPlatformRole | member_id, role, granted to Member | Gateway (admin only) |
| StartChanneliLogin | redirect_uri to authorize_url, state | Gateway |
| CompleteChanneliLogin | code, state to token pair, Member | Gateway |
| RegisterWithPassword | email, display_name, password to Member (pending verification), sends OTP | Gateway |
| VerifyEmailOtp | email, code to token pair, Member | Gateway |
| LoginWithPassword | email, password to token pair, Member | Gateway |
| RefreshSession | refresh_token to token pair | Gateway |
| Logout | refresh_token to empty | Gateway |
| GetSigningKeys | empty to JWKS (list of public keys) | Gateway, Tracker, Chat, Agents |
| CreatePersonalAccessToken | name, scopes, expires_at to token metadata and the plain token (shown once) | Gateway |
| ListPersonalAccessTokens | empty to list of token metadata | Gateway |
| RevokePersonalAccessToken | token_id to empty | Gateway |
| ValidatePersonalAccessToken | plain token to member_id, is_admin, is_bot, scopes | Agents, Gateway |
| IssueBotToken | bot_name, scopes to token | Agents (at startup, with an admin-provisioned secret) |

### tracker.v1.ProjectService

| RPC | Request to response | Called by |
|---|---|---|
| ListProjects | page to projects the caller can see | Gateway, Agents |
| GetProject | project_key to Project with members | Gateway, Agents |
| CreateProject | key, name, description, github_repo_full_name, lead_member_id to Project | Gateway (admin) |
| UpdateProject | project_key and changed fields to Project | Gateway |
| ListProjectMembers | project_key to list of ProjectMember with cached names | Gateway |
| AddProjectMember | project_key, member_id, role to ProjectMember | Gateway |
| RemoveProjectMember | project_key, member_id, role to empty | Gateway |
| CreateMilestone | project_key, name, due_date to Milestone | Gateway |
| ListMilestones | project_key to list of Milestone | Gateway |
| CreateLabel | project_key, name, color to Label | Gateway, Agents |
| ListLabels | project_key to list of Label | Gateway, Agents |

### tracker.v1.TaskService

| RPC | Request to response | Called by |
|---|---|---|
| ListTasks | filters (project_key, states, priorities, assignee_member_id, label_ids, due_before), page to tasks and next page | Gateway, Agents |
| ListMyTasks | filters, page to tasks assigned to the caller | Gateway, Agents |
| GetTask | task_key to Task with labels, subtasks, dependencies, cached member names | Gateway, Agents |
| CreateTask | project_key and fields to Task | Gateway, Agents |
| UpdateTask | task_key and changed fields to Task | Gateway, Agents |
| HandoffTask | task_key, to_member_id, note to Task | Gateway, Agents |
| SubmitForReview | task_key to Task (moves to In Review, marks the pull request ready) | Gateway |
| ApproveTask | task_key, decision, note to Task (approved moves to Done) | Gateway |
| AddComment | task_key, body_markdown, visibility to Comment | Gateway, Agents |
| ListComments | task_key, page to comments the caller may see | Gateway, Agents |
| GetTimeline | task_key, page to activity entries | Gateway, Agents |
| SearchTasks | query, project_key, page to tasks | Gateway, Agents |
| GetReviewContext | task_key to title, description, acceptance criteria, pull request info | Gateway (for the GitHub Action), Agents |

### tracker.v1.ReviewService

Called by the gateway after it has verified a GitHub webhook signature.

| RPC | Request to response | Called by |
|---|---|---|
| LinkPullRequest | repo_full_name, pr_number, title, branch_name, url, head_sha, state to the linked task key, or not-linked | Gateway |
| RecordCheckRun | repo_full_name, pr_number, name, conclusion, details_url, completed_at to empty | Gateway |
| RecordAgentReview | repo_full_name, pr_number, summary_markdown, notes_count, review_url, agent_run_id to empty | Gateway |

### chat.v1.ChatService

| RPC | Request to response | Called by |
|---|---|---|
| GetPresence | member_ids to list of member_id and online flag | Gateway |
| EnsureTaskThread | task_key, project_id to channel_id (creates the thread if needed) | Tracker, Gateway |
| PostSystemMessage | channel_id, body_markdown to message id (for things like "CHK-142 moved to In Review") | Tracker |
| CreateChannelFromMessage | message_id, title to channel_id (stretch) | Gateway |

## Events

All events go to the topic exchange `forge.events` and the routing key is the event type. Each consumer service has its own durable queue bound to the keys it cares about. Producers write to their `outbox_events` table in the same transaction as the change, and a relay publishes and marks `published_at`. Delivery is at-least-once, so consumers record `event_id` in `processed_events`.

| Event | Producer | Consumers | What each consumer does |
|---|---|---|---|
| member.created | Identity | Tracker, Chat | Insert into `member_cache`. |
| member.updated | Identity | Tracker, Chat | Update `member_cache` (skip if the cached `updated_at` is newer). |
| member.deactivated | Identity | Tracker, Chat | Tracker: mark cache status, set `needs_reassignment = true` on the member's open tasks, add a timeline entry, notify project mentors, never reassign. Chat: mark cache status so the UI can show them as deactivated, remove from presence. |
| project.created | Tracker | Chat | Create the project channel. |
| project.updated | Tracker | Chat | Update the project channel title. |
| project.member_added | Tracker | Chat | Add a row to `channel_members` for the project channel. |
| project.member_removed | Tracker | Chat | Remove the row, unless the member still has another role in that project. |
| task.created | Tracker | Agents | Triage agent runs and posts an internal comment. |
| task.updated | Tracker | Chat | Update the task thread title if one exists. |
| task.state_changed | Tracker | Chat, Agents | Chat posts a system message in the task thread. Agents use it for the nudge and standup inputs. |
| task.handed_off | Tracker | Chat | Add the new assignee to the task thread and post a system message. |
| task.submitted_for_review | Tracker | Chat, Agents | Chat posts a system message. Agents record it for the standup. |
| task.commented | Tracker | Agents | Agents record it for the standup. |
| task.approved | Tracker | Chat, Agents | Chat posts a system message. Agents record it for the standup. |
| pull_request.linked | Tracker | Chat | Post the link in the task thread. |
| review.check_completed | Tracker | Chat | Post the CI result in the task thread. |
| review.agent_completed | Tracker | Chat | Post the review summary link in the task thread. |
| chat.message_posted | Chat | Tracker, Agents | Tracker: if the message mentions a task key, add a timeline entry on that task. Agents: reserved for the Message to Task brownie feature. |

### Envelope

Every event is wrapped in the same envelope (`events/v1/envelope.proto`). On the wire it is the protobuf message sent as the AMQP body with content type `application/x-protobuf`, and `event_type` is repeated as the routing key.

| Field | Type | Notes |
|---|---|---|
| event_id | uuid string | unique per event, used for idempotency |
| event_type | string | the routing key, for example `task.handed_off` |
| occurred_at | timestamp | when the change was committed |
| producer | string | `identity`, `tracker`, `chat` or `agents` |
| correlation_id | string | from the `x-correlation-id` header of the request that caused it |
| schema_version | int | starts at 1 |
| payload | bytes | the event's payload message, serialized |

### Correlation id

The gateway reads `x-correlation-id` from the incoming HTTP request, or generates a uuid if it is missing. It sends it as gRPC metadata with the same key, services copy it into the envelope of any event they publish, consumers put it in their logs, and the agents service stores it in `agent_runs.correlation_id`.
