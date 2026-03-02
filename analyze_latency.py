import pandas as pd

# Read the CSV file without headers and with appropriate encoding
df = pd.read_csv("latency_log.csv", header=None, encoding='latin1', names=["query", "latency_seconds"])

# Display average, min, and max latency
avg_latency = df["latency_seconds"].mean()
min_latency = df["latency_seconds"].min()
max_latency = df["latency_seconds"].max()

print(f"Average Latency: {avg_latency:.2f} seconds")
print(f"Minimum Latency: {min_latency:.2f} seconds")
print(f"Maximum Latency: {max_latency:.2f} seconds")
