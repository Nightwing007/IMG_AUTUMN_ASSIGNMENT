FROM node:24-slim AS build
WORKDIR /app
COPY services/agents/package*.json ./
RUN npm ci
COPY contracts /contracts
COPY services/agents ./
RUN npm install -g @bufbuild/buf && buf generate /contracts --template /contracts/buf.gen.yaml && npm run build

FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production
COPY services/agents/package*.json ./
RUN npm ci --omit=dev
COPY --from=build /app/dist ./dist
EXPOSE 3001
CMD ["node", "dist/main.js"]
