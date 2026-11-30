import cookie from "@fastify/cookie";
import cors from "@fastify/cors";
import Fastify from "fastify";

import { registerHealthRoutes } from "./api/health_routes.js";
import { loadConfig } from "./config.js";

async function main(): Promise<void> {
  const config = loadConfig();
  const app = Fastify({ logger: { name: "gateway" } });

  await app.register(cors, { origin: config.webOrigin, credentials: true });
  await app.register(cookie);
  await registerHealthRoutes(app);

  await app.listen({ port: config.httpPort, host: "0.0.0.0" });
  app.log.info(`listening on ${config.httpPort}`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
