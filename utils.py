
import pandas as pd

def format_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Standardizes column names:
    - Lowercases everything
    - Replaces spaces with underscores
    - Replaces dots with underscores
    """
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace(".", "_")
    )
    return df
