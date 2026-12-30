# Phase 11 architecture

The separate graph_learning package uses immutable scenario contracts, replay and policy digests. A local experiment builds observations before consulting the teacher. Labels and features have separate loaders. Production dispatch, validation, prediction and simulation remain independent of graph inference.

The typed encoder uses two residual RGCNConv layers with six relation matrices over a shared train and resource feature space. Train and resource type indicators distinguish the node kinds. This is relational heterogeneous message passing on a flattened graph. GCN, GraphSAGE and GAT share the same typed node inputs and repeated directed adjacencies but ignore relation labels inside aggregation. Continuous pair attributes enter the prediction head. No claim of edge-conditioned attention is made.

The system outputs pair preferences for review only. Read [schema](RAILWAY_GRAPH_SCHEMA.md), [evaluation](GNN_BENCHMARK.md) and [limitations](RESEARCH_LIMITATIONS.md).
