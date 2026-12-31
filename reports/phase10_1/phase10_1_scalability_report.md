# Phase 10.1 Scalability Report

## Findings

1. Throughput increased from 55.15 RPS at 1 client to 105.15 RPS at 5 clients. It declined to 98.49 RPS at 10 clients.
2. P95 HTTP latency increased from 36.42 ms at 1 client to 65.73 ms at 5, then 143.14 ms at 10.
3. The latency increase began substantially between 5 and 10 clients.
4. No HTTP failures or timeouts occurred. The error rate remained 0% in all measured requests.
5. The backend CPU stop condition was triggered at 10 clients: Docker reported 122.81% CPU for the backend, with PostgreSQL at 20.96%, in the only completed 10-client repetition.
6. No 503 capacity errors or budget warnings were observed. However, the resource stop occurred before 25/50-client testing, so concurrency capacity was not established.
7. Persistence remained successful for every response. Database/monitoring behavior stayed available after the benchmark.

## Potential bottlenecks

- Single Uvicorn process and synchronous/CPU analysis may limit scaling.
- Derived analysis persistence and PostgreSQL writes become more important as concurrency rises.
- The Docker deployment has no container CPU or memory limit, so host/container scheduling effects influence observed CPU.
- Docker CPU values above 100% indicate multi-core use and must not be interpreted as a 100% single-core fraction.

## Internal versus external latency

Mean internal `processing_duration_ms` was 3.10 ms at 1 client, 3.84 ms at 5 and 5.14 ms at 10. This is much lower than mean HTTP wall latency, showing persistence/network/queue/scheduling overheads and concurrency effects between the internal service result and HTTP response completion. Browser-observed latency was not measured in this run.

## P95 target context

The original contextual P95 target of 1 second was not exceeded. This is local Docker evidence only. It does not establish exact NFR-02 verification because the original environment was Colab CPU, not Docker Desktop on Windows.

## Capacity conclusion

The result supports a small local scaling improvement through 5 clients but indicates latency and CPU pressure at 10. It does not establish production capacity. Based on the predeclared stop threshold, 25 and 50 concurrent clients were not attempted.
