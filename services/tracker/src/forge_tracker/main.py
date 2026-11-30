import asyncio

import grpc
import structlog
from grpc_health.v1 import health, health_pb2, health_pb2_grpc

from forge_tracker.config import load_settings
from forge_tracker.logging_setup import configure_logging


async def serve() -> None:
    settings = load_settings()
    configure_logging()
    logger = structlog.get_logger()

    server = grpc.aio.server()
    health_servicer = health.aio.HealthServicer()
    health_pb2_grpc.add_HealthServicer_to_server(health_servicer, server)
    await health_servicer.set("", health_pb2.HealthCheckResponse.SERVING)

    server.add_insecure_port(f"[::]:{settings.grpc_port}")
    await server.start()
    logger.info(f"listening on {settings.grpc_port}")
    await server.wait_for_termination()


def main() -> None:
    asyncio.run(serve())


if __name__ == "__main__":
    main()
