# ─── Build Stage ──────────────────────────────────────────────────────
FROM eclipse-temurin:21-jdk-alpine AS builder
WORKDIR /build

# Copy Maven wrapper and POM files first (leverage Docker layer caching)
COPY pom.xml .
COPY harness-core/pom.xml harness-core/
COPY harness-agents/pom.xml harness-agents/
COPY harness-agui/pom.xml harness-agui/
COPY harness-collaboration/pom.xml harness-collaboration/
COPY harness-persistence/pom.xml harness-persistence/
COPY harness-ingestion/pom.xml harness-ingestion/
COPY harness-local/pom.xml harness-local/
COPY harness-web/pom.xml harness-web/
COPY harness-security/pom.xml harness-security/
COPY fin-india/fin-india-core/pom.xml fin-india/fin-india-core/
COPY fin-india/fin-india-agents/pom.xml fin-india/fin-india-agents/
COPY fin-india/fin-india-connectors/pom.xml fin-india/fin-india-connectors/
COPY harness-app/pom.xml harness-app/

# Download dependencies (cached layer)
RUN ./mvnw dependency:go-offline -B || true

# Copy source code
COPY . .

# Build the application
RUN ./mvnw clean package -DskipTests -B

# ─── Dev Stage (for docker-compose.dev.yml) ───────────────────────────
FROM eclipse-temurin:21-jdk-alpine AS dev
WORKDIR /app
COPY --from=builder /build/harness-app/target/*.jar app.jar
EXPOSE 8080 5005
ENTRYPOINT ["java", "-jar", "app.jar"]

# ─── Runtime Stage ────────────────────────────────────────────────────
FROM eclipse-temurin:21-jre-alpine AS runtime

RUN addgroup -S nivesh && adduser -S nivesh -G nivesh

WORKDIR /app

COPY --from=builder /build/harness-app/target/*.jar app.jar

RUN chown -R nivesh:nivesh /app

USER nivesh

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --retries=3 --start-period=30s \
  CMD curl -f http://localhost:8080/actuator/health || exit 1

ENTRYPOINT ["java", "-jar", "app.jar"]