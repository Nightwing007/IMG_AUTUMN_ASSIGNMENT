# Contracts

The only thing shared between services. Protobuf files live in `proto/forge/<package>/v1/`, and each service generates its own types from them. Generated code is not committed (it is in `.gitignore`).

| Path | Contents |
|---|---|
| `common/v1` | Paging messages |
| `identity/v1` | `Member` and the `IdentityService` |
| `tracker/v1` | Projects, tasks, and the Project, Task and Review services |
| `chat/v1` | `ChatService` |
| `events/v1` | The event envelope and one payload message per event |

## Checking the files

Needs [buf](https://buf.build/docs/installation) (`npm i -g @bufbuild/buf`).

```
cd contracts
buf lint
buf breaking --against '.git#subdir=contracts'
```

## Generating code per service

Run these from the service folder. Each one writes into a git-ignored folder.

| Service | Tool | Command | Output |
|---|---|---|---|
| tracker (Python) | grpcio-tools | `python scripts/generate_protos.py` | `src/forge_tracker/generated` |
| identity (Ruby) | grpc-tools | `bundle exec rake protos:generate` | `lib/generated` |
| chat (C#) | Grpc.Tools | automatic on `dotnet build`, the csproj has a `Protobuf` item pointing at `contracts/proto` | `obj/` |
| agents (TypeScript) | ts-proto through buf | `npm run generate` | `src/generated` |
| gateway (TypeScript) | ts-proto through buf | `npm run generate` | `src/generated` |

The web app does not use the protobuf files, it talks REST to the gateway.

## Rules

- Enums start with `_UNSPECIFIED = 0`.
- Never reuse or renumber a field. Add new fields with new numbers. `buf breaking` checks this.
- Events carry only what consumers need to update their caches or react. They are not a copy of the whole entity.
