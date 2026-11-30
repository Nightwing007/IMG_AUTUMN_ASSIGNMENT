export interface AgentsConfig {
  httpPort: number;
  databaseUrl: string;
  rabbitmqUrl: string;
  identityAddress: string;
  trackerAddress: string;
  anthropicApiKey: string;
}

export function loadConfig(): AgentsConfig {
  return {
    httpPort: Number(process.env.PORT ?? 3001),
    databaseUrl: process.env.DATABASE_URL ?? "postgres://agents:agents@localhost:5435/agents",
    rabbitmqUrl: process.env.RABBITMQ_URL ?? "amqp://forge:forge@localhost:5672",
    identityAddress: process.env.IDENTITY_GRPC_ADDRESS ?? "localhost:50051",
    trackerAddress: process.env.TRACKER_GRPC_ADDRESS ?? "localhost:50052",
    anthropicApiKey: process.env.ANTHROPIC_API_KEY ?? "",
  };
}
