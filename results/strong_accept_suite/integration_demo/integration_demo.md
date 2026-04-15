# Integration Demo

RevMemGate is designed as a plug-in runtime between observation, memory storage, retrieval, and downstream action.

## Minimal API
- `log_evidence(x)`
- `promote(candidate)`
- `retrieve(query, policy)`
- `revoke(source_id)`

## Placement
1. Observation layer emits raw evidence.
2. Promotion layer constructs candidate memories.
3. Retrieval layer filters by lineage health, contradiction state, and policy.
4. Revocation manager propagates descendant invalidation.
