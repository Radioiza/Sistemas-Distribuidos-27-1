FROM golang:1.25-alpine AS compilador
WORKDIR /src
COPY main.go .
RUN CGO_ENABLED=0 go build -o /saludo main.go

FROM alpine:3.22
COPY --from=compilador /saludo /usr/local/bin/saludo
USER 65534:65534
ENTRYPOINT ["/usr/local/bin/saludo"]
