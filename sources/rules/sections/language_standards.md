## Language Standards (Dual-First-Class: Go & Python)

- **Go**:
  - Structured logging with `log/slog` (no raw `fmt.Println` in production code).
  - Concurrency checks with `go test -race`.
  - In-process CLI contract testing via `app.Run(args, in, out)`.
  - Property-Based Testing with `rapid` or `testing/quick`.
- **Python**:
  - Structured logging with `structlog` or standard `logging` JSON formatter.
  - Concurrency checks with `pytest-asyncio` / unhandled task checks.
  - In-process CLI contract testing via Click `CliRunner` or `argparse` handlers.
  - Property-Based Testing with `hypothesis`.
