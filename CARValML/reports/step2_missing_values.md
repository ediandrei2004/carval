# Step 2: handling skipped form fields (2026-10-12T12:45:22)

All variants use the eu_v2 form features, fit on train, scored on **val**.
Selection rule (fixed before running): lowest minimal-form MAE with full-form
MAE at most 2% worse than eu_v2.

| variant | scenario | n | mae | rmse | r2 | mape | mdape | within_10 | within_20 |
|---|---|---|---|---|---|---|---|---|---|
| eu_v2 (median / most-frequent fill) | full form | 16173 | 5,940.5 | 12,316.3 | 0.942 | 12.1 | 8.4 | 57.1 | 85.2 |
| eu_v2 (median / most-frequent fill) | minimal form | 16173 | 15,286.6 | 31,207.8 | 0.626 | 35.1 | 22.1 | 25.0 | 46.2 |
| native missing | full form | 16173 | 5,931.8 | 12,341.3 | 0.941 | 12.1 | 8.5 | 57.3 | 85.4 |
| native missing | minimal form | 16173 | 14,901.8 | 30,702.2 | 0.638 | 32.6 | 20.8 | 25.6 | 48.4 |
| native missing + dropout 0.25 | full form | 16173 | 6,011.4 | 12,680.7 | 0.938 | 12.1 | 8.5 | 56.7 | 85.3 |
| native missing + dropout 0.25 | minimal form | 16173 | 10,081.8 | 20,897.7 | 0.832 | 20.0 | 14.0 | 37.2 | 64.7 |
| native missing + dropout 0.50 | full form | 16173 | 6,075.4 | 12,736.0 | 0.938 | 12.2 | 8.7 | 56.2 | 85.0 |
| native missing + dropout 0.50 | minimal form | 16173 | 9,425.0 | 19,568.2 | 0.853 | 18.3 | 13.1 | 39.1 | 68.2 |
| native missing + dropout 0.75 | full form | 16173 | 6,056.4 | 12,544.3 | 0.940 | 12.2 | 8.6 | 56.3 | 84.8 |
| native missing + dropout 0.75 | minimal form | 16173 | 9,128.9 | 19,135.2 | 0.859 | 17.5 | 12.6 | 40.8 | 70.2 |
| native missing + dropout 1.00 | full form | 16173 | 6,083.7 | 12,618.2 | 0.939 | 12.3 | 8.8 | 56.0 | 84.5 |
| native missing + dropout 1.00 | minimal form | 16173 | 9,003.7 | 18,952.3 | 0.862 | 17.1 | 12.4 | 41.4 | 71.2 |
| naive median (model family + year) | minimal form | 16173 | 9,773.7 | 21,285.0 | 0.826 | 20.3 | 12.8 | 40.6 | 68.0 |

**Chosen:** native missing + dropout 0.75
