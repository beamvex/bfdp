import pandas as pd

# Read Parquet file into a DataFrame
df = pd.read_parquet("flattened.parquet")

# Display the DataFrame
print(df)
