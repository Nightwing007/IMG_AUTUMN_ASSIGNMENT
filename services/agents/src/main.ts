import { createHttpServer } from "./api/http_server.js";
import { loadConfig } from "./config.js";
import { logger } from "./logger.js";

const config = loadConfig();
const server = createHttpServer();

server.listen(config.httpPort, () => {
  logger.info(`listening on ${config.httpPort}`);
});
