require "spec_helper"
require "identity/config"

RSpec.describe Identity::Config do
  it "listens on 50051 when GRPC_PORT is not set" do
    expect(described_class.new({}).grpc_port).to eq(50051)
  end

  it "reads the port from GRPC_PORT" do
    expect(described_class.new({ "GRPC_PORT" => "6000" }).grpc_port).to eq(6000)
  end
end