import pandas as pd

# Load your manually updated CSV
df = pd.read_csv("query_log.csv")

# --- 1. User Feedback Summary ---
total_queries = len(df)
positive_feedback = (df['user_feedback'].str.lower() == 'yes').sum()
negative_feedback = total_queries - positive_feedback
positive_feedback_pct = (positive_feedback / total_queries) * 100
negative_feedback_pct = 100 - positive_feedback_pct

# --- 2. SQL Query Accuracy ---
sql_df = df[df['response_source'].str.lower() == 'sql']
sql_accuracy = (sql_df['user_feedback'].str.lower() == 'yes').sum() / len(sql_df) * 100 if len(sql_df) else 0

# --- 3. Fallback Query Accuracy ---
fallback_df = df[df['response_source'].str.contains('fallback', case=False, na=False)]
fallback_accuracy = (fallback_df['user_feedback'].str.lower() == 'yes').sum() / len(fallback_df) * 100 if len(fallback_df) else 0

# --- 4. Fallback Effectiveness (same as fallback accuracy) ---
fallback_effectiveness = fallback_accuracy

# --- 5. Latency ---
avg_latency = df['latency_seconds'].mean()
min_latency = df['latency_seconds'].min()
max_latency = df['latency_seconds'].max()

# --- Print results ---
print("=== IPL Stats Explorer Metrics ===")
print(f"Total Queries: {total_queries}")
print(f"User Feedback Summary: {positive_feedback_pct:.2f}% Yes, {negative_feedback_pct:.2f}% No")
print(f"SQL Query Accuracy: {sql_accuracy:.2f}%")
print(f"Fallback Query Accuracy: {fallback_accuracy:.2f}%")
print(f"Fallback Effectiveness: {fallback_effectiveness:.2f}%")
print(f"Latency -> Avg: {avg_latency:.2f}s, Min: {min_latency:.2f}s, Max: {max_latency:.2f}s")

