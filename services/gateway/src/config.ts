export interface GatewayConfig {
  httpPort: number;
  webOrigin: string;
  identityAddress: string;
  trackerAddress: string;
  chatAddress: string;
  agentsAddress: string;
  githubWebhookSecret: string;
}

export function loadConfig(): GatewayConfig {
  return {
    httpPort: Number(process.env.PORT ?? 8080),
    webOrigin: process.env.WEB_ORIGIN ?? "http://localhost:5173",
    identityAddress: process.env.IDENTITY_GRPC_ADDRESS ?? "localhost:50051",
    trackerAddress: process.env.TRACKER_GRPC_ADDRESS ?? "localhost:50052",
    chatAddress: process.env.CHAT_GRPC_ADDRESS ?? "localhost:50053",
    agentsAddress: process.env.AGENTS_GRPC_ADDRESS ?? "localhost:50054",
    githubWebhookSecret: process.env.GITHUB_WEBHOOK_SECRET ?? "",
  };
}
