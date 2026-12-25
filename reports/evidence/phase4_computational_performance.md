# Phase 4 Computational Performance

The recorded warm in-process run processed 60 development scenarios. Median component timings were:

- model prediction: 0.979 ms;
- static URL analysis: 0.029 ms;
- financial rules: 0.264 ms;
- model explanation: 50.560 ms.

Complete warm analysis median/P95/P99: 51.836/77.397/80.700 ms; serial throughput: 17.903 messages/second.

Measurements exclude API, database, client, network and cold-start costs. They are not a load-test or capacity result. Hardware was an Intel Core i7-8700-class 6-core/12-thread CPU, 31.73 GB RAM, Windows 10, Python 3.10.11.
