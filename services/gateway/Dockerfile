FROM node:24-slim AS build
WORKDIR /app
COPY services/gateway/package*.json ./
RUN npm ci
COPY contracts /contracts
COPY services/gateway ./
RUN npm install -g @bufbuild/buf && buf generate /contracts --template /contracts/buf.gen.yaml && npm run build

FROM node:24-slim
WORKDIR /app
ENV NODE_ENV=production
COPY services/gateway/package*.json ./
RUN npm ci --omit=dev
COPY --from=build /app/dist ./dist
EXPOSE 8080
CMD ["node", "dist/main.js"]
