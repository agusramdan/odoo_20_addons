# Indonesian payroll tracer tickets

Status: ready-for-agent

## Source

This approved ticket breakdown decomposes [Indonesian payroll ready slices](../indonesian-payroll-ready-slices/spec.md) into independent, demoable paths. Its existing four implementation tickets remain unchanged and are the parent context for the child tickets here.

## Dependency order

Tickets 01, 04, 05, 06, and 07 can start immediately. Tickets 02 and 03 extend the wage-basis path from 01. Tickets 08 through 13 extend the classification and fail-closed path from 07. Each ticket states its blockers explicitly.
