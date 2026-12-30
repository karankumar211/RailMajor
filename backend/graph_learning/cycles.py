import networkx as nx

def cycles(g,probs):
    graph=nx.DiGraph()
    for q,p in zip(g["pairs"],probs,strict=True):
        i,j=q["key"][:2]
        if p!=.5: graph.add_edge(*((i,j) if p>.5 else (j,i)))
    return [sorted(c) for c in nx.strongly_connected_components(graph) if len(c)>1]
