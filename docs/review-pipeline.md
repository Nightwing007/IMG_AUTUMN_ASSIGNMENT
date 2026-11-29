# Review pipeline

## Linking a pull request to a task

A pull request is tied to a task by the task key in its branch name or title. The match is case-insensitive and looks for `<project key>-<number>`:

- branch `chk-142-add-oauth-callback`
- title `CHK-142: Add OAuth callback`

The gateway forwards the `pull_request` webhook to Tracker's `LinkPullRequest`. Tracker takes the first match whose project key exists and whose repository equals that project's `github_repo_full_name`. The branch name wins over the title if both match different tasks. If nothing matches, nothing is linked and the PR is left alone.

## Sequence

```mermaid
sequenceDiagram
    actor Dev as Developer
    actor Mentor
    participant Web
    participant GW as Gateway
    participant TR as Tracker
    participant GH as GitHub
    participant GA as GitHub Actions
    participant Ag as Claude review job
    participant Chat

    Dev->>GH: push branch chk-142-..., open draft PR
    GH->>GW: webhook pull_request (opened)
    GW->>GW: verify X-Hub-Signature-256
    GW->>TR: LinkPullRequest
    TR->>TR: save pull_request_links, timeline entry
    TR-->>Chat: event pull_request.linked

    Dev->>Web: move CHK-142 to In Review
    Web->>GW: PATCH /api/v1/tasks/CHK-142
    GW->>TR: SubmitForReview
    TR->>GH: mark PR ready (GitHub App)
    TR-->>Chat: event task.submitted_for_review

    GH->>GA: pull_request ready_for_review
    GA->>GA: job ci: tests, lint, build
    GA->>GH: check run result
    GH->>GW: webhook check_run (completed)
    GW->>TR: RecordCheckRun
    TR->>TR: timeline "CI passed"
    TR-->>Chat: event review.check_completed

    GA->>GW: GET /api/v1/tasks/CHK-142/review-context (bot PAT)
    GW->>TR: GetReviewContext
    TR-->>GW: acceptance criteria
    GW-->>Ag: review context
    Ag->>GH: read diff, post PR review (inline + summary, never approves)
    GH->>GW: webhook pull_request_review (submitted)
    GW->>TR: RecordAgentReview
    TR->>TR: timeline "Claude review: 3 notes"
    TR-->>Chat: event review.agent_completed

    Mentor->>Web: open CHK-142, read checks and review
    Mentor->>GW: POST /api/v1/tasks/CHK-142/approve
    GW->>TR: ApproveTask
    TR->>TR: approvals row, state = done
    TR->>GH: approve PR through the App (optional)
    TR-->>Chat: event task.approved
```

## Rules

- The GitHub App needs read access to pull requests and checks, and write access to pull requests (to mark ready and, optionally, approve).
- The Claude review job is identified by its review being submitted by the bot account. The gateway only forwards a `pull_request_review` as an agent review when the reviewer login is the configured bot login and the review state is `COMMENTED`. A review with state `APPROVED` from the bot is ignored and logged.
- The agent never approves and never merges. Only `ApproveTask`, called by a mentor or admin of the project, moves a task to Done.
- If the mentor requests changes (`ApproveTask` with `changes_requested`) the task goes back to In Progress.
- Webhook handling is idempotent: `RecordCheckRun` and `RecordAgentReview` upsert on the PR and the check or review identity, so a redelivered webhook does not add a second timeline entry.

## Workflow file template

This goes in the project repository as `.github/workflows/forge-review.yml`. The `FORGE_URL` and `FORGE_BOT_PAT` secrets come from the project's bot PAT. The action input names are written from the Claude Code Action docs and should be checked against the current version when I set it up for real.

```yaml
name: forge-review

on:
  pull_request:
    types: [ready_for_review, synchronize]

jobs:
  ci:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npm ci
      - run: npm run lint
      - run: npm test
      - run: npm run build

  claude-review:
    needs: ci
    if: github.event.pull_request.draft == false
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Find the task key
        id: task
        run: |
          key=$(echo "${{ github.head_ref }} ${{ github.event.pull_request.title }}" | grep -oiE '[a-z]{2,6}-[0-9]+' | head -n1 | tr a-z A-Z)
          echo "key=$key" >> "$GITHUB_OUTPUT"

      - name: Fetch acceptance criteria from Forge
        if: steps.task.outputs.key != ''
        run: |
          curl -sf -H "Authorization: Bearer ${{ secrets.FORGE_BOT_PAT }}" \
            "${{ secrets.FORGE_URL }}/api/v1/tasks/${{ steps.task.outputs.key }}/review-context" \
            -o review-context.json

      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: |
            Review this pull request against the task in review-context.json.
            Check each acceptance criterion and say whether the diff meets it.
            Leave inline comments for real problems and finish with a short summary.
            Do not approve the pull request and do not merge it.
```

The review-context response has `{ key, title, description_markdown, acceptance_criteria_markdown, pull_request: { url, branch_name } }`.
