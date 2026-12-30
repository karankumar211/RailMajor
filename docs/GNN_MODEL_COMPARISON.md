# Validation selection and locked comparison

33 main fits used seeds 42, 1042 and 2042. The linear model used one configuration. All other families used widths 32 and 48. Training used AdamW at 0.001, dropout 0.1, batches of 24 graphs and up to 28 epochs with five-epoch validation loss patience. No failed main fits. Rank complete coverage first, then validation balanced accuracy, mean scenario accuracy, lower loss and model size. Selection uses the best individual seed. The small winning margin is sensitive to this choice.

| Family | Validation balanced accuracy mean and sample SD at selected width | Locked balanced accuracy | Locked F1 |
|---|---:|---:|---:|
| Logistic | .8590 +/- .0032 | .8613 | .8492 |
| MLP | .9093 +/- .0036 | .9254 | .9196 |
| GCN | .9169 +/- .0048 | .9263 | .9206 |
| GraphSAGE | .9191 +/- .0033 | .9259 | .9201 |
| GAT | .9180 +/- .0029 | .9228 | .9167 |
| Relational | .9214 +/- .0022 | .9274 | .9218 |

The selected seed 42 relational model used width 48 and 40801 parameters. The same-width MLP has 8449 parameters. This is a capacity confound. The GNN's 59 wins, 11 ties and 8 losses against MLP yield a 0.427 percentage point mean scenario accuracy improvement (4000 scenario bootstrap draws, 95% interval 0.164 to 0.689). Against Aging the improvement is 4.359 points (3.562 to 5.158), with 59 wins, 13 ties and 6 losses.

The validation learning curve at 20, 40, 80, 120 and 192 graphs was .8929, .9115, .9134, .9147 and .9233. Further data may help. No extrapolated sample target is established.
