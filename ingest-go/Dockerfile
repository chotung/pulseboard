# Build stage
FROM golang:1.21-alpine AS builder

WORKDIR /build

COPY . .

RUN CGO_ENABLED=0 go build -o ingest-api .

# Final stage
FROM alpine:latest

RUN apk add --no-cache ca-certificates

COPY --from=builder /build/ingest-api /ingest-api

EXPOSE 8080

CMD ["/ingest-api"]
