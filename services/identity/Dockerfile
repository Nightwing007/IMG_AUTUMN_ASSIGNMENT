FROM ruby:3.3-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev && rm -rf /var/lib/apt/lists/*
COPY services/identity/Gemfile services/identity/Gemfile.lock ./
RUN bundle install
COPY contracts /contracts
COPY services/identity ./
RUN mkdir -p lib/generated && bundle exec grpc_tools_ruby_protoc -I /contracts/proto --ruby_out=lib/generated --grpc_out=lib/generated $(find /contracts/proto/forge/common /contracts/proto/forge/identity /contracts/proto/forge/events /contracts/proto/forge/tracker -name "*.proto")
EXPOSE 50051
CMD ["bundle", "exec", "ruby", "bin/server"]