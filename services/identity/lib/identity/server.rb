require "logger"
require "grpc"
require "grpc/health/checker"

require_relative "config"

module Identity
  class Server
    def initialize(config: Config.new, logger: Logger.new($stdout))
      @config = config
      @logger = logger
    end

    def run
      grpc_server = GRPC::RpcServer.new
      grpc_server.add_http2_port("0.0.0.0:#{@config.grpc_port}", :this_port_is_insecure)
      grpc_server.handle(health_checker)

      @logger.info("listening on #{@config.grpc_port}")
      grpc_server.run_till_terminated_or_interrupted(["SIGINT", "SIGTERM"])
    end

    private

    def health_checker
      checker = Grpc::Health::Checker.new
      checker.add_status("", Grpc::Health::V1::HealthCheckResponse::ServingStatus::SERVING)
      checker
    end
  end
end