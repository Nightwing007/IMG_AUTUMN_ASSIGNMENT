module Identity
  class Config
    attr_reader :grpc_port, :database_url, :rabbitmq_url

    def initialize(environment = ENV)
      @grpc_port = Integer(environment.fetch("GRPC_PORT", "50051"))
      @database_url = environment.fetch("DATABASE_URL", "postgres://identity:identity@localhost:5432/identity")
      @rabbitmq_url = environment.fetch("RABBITMQ_URL", "amqp://forge:forge@localhost:5672")
    end
  end
end