# Raw Dataset Inputs

Place optional downloaded datasets here.

Recommended Kaggle source:

- Cloud Budget Dataset: https://www.kaggle.com/datasets/rasikaekanayakadevlk/cloud-budget-dataset

After downloading the CSV, normalize it into the AWS CUR-compatible sample used by the app:

```bash
make kaggle-data INPUT=data/raw/cloud_budget_dataset.csv
```

The generated demo path is `data/samples/aws_cur_sample.csv`.
