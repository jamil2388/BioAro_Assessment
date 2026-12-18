import pandas as pd
from pathlib import Path

file_vitals_sample = 'vitals_sample.csv'
csv_path = Path(file_vitals_sample)

df = pd.read_csv(csv_path)

print("\n=== DATASET OVERVIEW ===")
print(f"# of Rows: {len(df)}")
print(f"# of Columns: {len(df.columns)}")
print(f"Unique captures : {df['capture_id'].nunique()}")
print(f"Unique subjects : {df['subject_id'].nunique()}")

print("\n=== COLUMN TYPES ===")
print(f"{df.dtypes}")

# Show missing values across each column (default axis=0)
print("\n=== MISSING VALUES ===")
print(df.isnull().sum())

print("\n=== DUPLICATE CHECKS ===")
print(f"Duplicate rows : {df.duplicated().sum()}")
print(f"Duplicate capture IDs : {df['capture_id'].duplicated().sum()}")

print("\n=== NUMERIC SUMMARY ===")
print(df.describe().round(2))

print("\n=== CATEGORICAL SUMMARY ===")
for col in ["fitzpatrick", "lighting", "motion", "ref_device"]:
    print(f"col : {col}")
    print(df[col].value_counts())

# Returns a lazy DataFrameGroupBy object (not a table or a shape tuple) that maps each unique subject_id
# to a slice of rows from df. Its "size" is the number of unique groups (len(g) or g.ngroups),
# while each group's row count is given by .size()
print("\n=== CAPTURES PER SUBJECT ===")
print(df.groupby("subject_id").size().describe())

print("\n=== COMBINED CAPTURE CONDITIONS ===")
print(
    df.groupby(["fitzpatrick", "lighting", "motion"])
      .size()
      .to_string()
)

print("\n=== REFERENCE TIMING ===")
print(df["ref_offset_s"].describe().round(2))

print("\n=== SIGNAL QUALITY ===")
print(
    df[["capture_duration_s", "usable_window_s", "frames_dropped_pct"]]
      .describe()
      .round(2)
)


