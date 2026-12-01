# IMG Forge

IMG Forge is a task tracker for IMG built as a set of small services in different languages. Mentors raise tasks and hand them to developers, developers open pull requests, and a Claude agent reads each pull request against the task's acceptance criteria before a mentor approves. Chat between mentor and developer is its own real-time service. The services share nothing except protobuf contracts and events on a message broker, so the "kernel" problem (who owns a Member?) has to be solved with ids, caches and events instead of imports and joins.

## Stack

| Service | Language | Main libraries |
|---|---|---|
| identity (kernel) | Ruby 3.3 | grpc, ActiveRecord + pg, bcrypt, jwt, bunny, rspec |
| tracker | Python 3.12 | grpc.aio, SQLAlchemy 2 (async) + asyncpg, Alembic, aio-pika, githubkit, pydantic-settings, structlog, pytest |
| chat | C# / .NET 8 | ASP.NET Core SignalR, Grpc.AspNetCore, EF Core + Npgsql, RabbitMQ.Client, JwtBearer, xUnit |
| agents (AI, MCP, agents) | TypeScript / Node 24 | @modelcontextprotocol/sdk, @anthropic-ai/sdk, @grpc/grpc-js, amqplib, node-cron, pg + kysely, zod, pino |
| gateway (BFF) | TypeScript / Node 24 | fastify, @grpc/grpc-js, jose, @octokit/webhooks, pino |
| web | TypeScript + React | vite, react-router, @tanstack/react-query, @dnd-kit/core, @microsoft/signalr, react-markdown, cmdk, tailwindcss |
| contracts | Protocol Buffers | buf, generated per language |

Broker: RabbitMQ with one topic exchange, `forge.events`. Database: PostgreSQL 16, one per service (the gateway has none).

## Repo layout

```
contracts/          protobuf files and buf config, the only thing shared between services
services/identity   Ruby, members, roles, tokens
services/tracker    Python, projects, tasks, comments, review records
services/chat       C#, channels, messages, presence
services/agents     TypeScript, MCP server and Claude agents
services/gateway    TypeScript, public REST API and GitHub webhooks
web/                React single page app
docs/               proposal, data model, contracts, MCP, review pipeline
```

Each service uses the same internal layers: `api/` for transport handlers, `services/` for use-cases, `repositories/` for database access, `domain/` for entities and enums, and `events/` for broker code.

## Docs

- [Proposal and service map](docs/proposal.md)
- [Data model](docs/data-model.md)
- [Contracts and events](docs/contracts.md)
- [MCP server](docs/mcp.md)
- [Review pipeline](docs/review-pipeline.md)
- [Wireframes (Figma)](https://www.figma.com/design/NregtZnixVgtKTwmpMvH2x): board, task page, chat panel, review timeline

## How to run

Coming in the next checkpoint: `docker compose up` to start everything and a seed command that creates sample members, projects, tasks and a chat history. The compose file and Dockerfiles exist already, but the services only start and log that they are listening.
