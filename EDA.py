from datasets import load_dataset
import pandas as pd

ds = load_dataset("G4KMU/t2-ragbench", "ConvFinQA")
df = ds["turn_0"].to_pandas()

print(df.shape)
print(df.columns.tolist())
print(df.head(3))

print("Unique PDFs:", df["file_name"].nunique())
print("Unique companies:", df["company_name"].nunique())

print(
    df.groupby("file_name")
      .size()
      .sort_values(ascending=False)
      .head(10)
)