FROM node:24-bookworm-slim AS frontend
WORKDIR /build/web
RUN npm install --global pnpm@11.25.0
COPY web/package.json web/pnpm-lock.yaml web/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY web/ ./
RUN pnpm build

FROM python:3.14-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY dna_lab/ dna_lab/
COPY --from=frontend /build/web/dist/ web/dist/
CMD ["sh", "-c", "exec python -m uvicorn dna_lab.hosted:create_hosted_app --factory --host 0.0.0.0 --port ${PORT:-10000}"]
