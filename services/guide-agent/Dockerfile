FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS dependencies
WORKDIR /app/services/guide-agent
COPY services/guide-agent/package.json services/guide-agent/package-lock.json ./
RUN npm ci --omit=dev --omit=optional --ignore-scripts --no-audit --no-fund

FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb
LABEL org.opencontainers.image.source="https://github.com/picketfence-labs/konnect-agent-mcp-e2e"
WORKDIR /app/services/guide-agent
COPY --from=dependencies /app/services/guide-agent/node_modules ./node_modules
COPY services/guide-agent/package.json ./
COPY services/guide-agent/src ./src
COPY shared /app/shared
ENV E2E_PRESENTATION=1
USER 10001:10001
EXPOSE 8000
CMD ["node", "src/main.mjs"]
