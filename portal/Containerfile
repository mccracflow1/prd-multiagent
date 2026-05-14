# Stage 1: Build
FROM docker.io/node:20-alpine AS builder

LABEL managed-by="containerization-agent" folder="./portal" version="1.0.0"

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci --ignore-scripts

COPY . .
RUN npm run build

# Stage 2: Serve
FROM docker.io/nginxinc/nginx-unprivileged:1.25-alpine

COPY --from=builder /app/dist/portal/browser /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD wget -qO- http://localhost:8080/ || exit 1
