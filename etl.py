
import os
import json
import pandas as pd
from sqlalchemy import create_engine
from process_json import extract_match_info, extract_ball_data
from utils import format_columns

def process_json_files(data_dir):
    match_info_list = []
    ball_data_list = []

    for filename in os.listdir(data_dir):
        if filename.endswith(".json"):
            file_path = os.path.join(data_dir, filename)
            with open(file_path, 'r', encoding='utf-8') as f:
                match = json.load(f)
                match_info = extract_match_info(match)
                ball_data = extract_ball_data(match)

                if match_info and ball_data:
                    match_info_list.append(match_info)
                    ball_data_list.extend(ball_data)

    df_matches = pd.DataFrame(match_info_list)
    df_balls = pd.DataFrame(ball_data_list)
    return df_matches, df_balls

def generate_batting_stats(df_balls):
    df = df_balls.groupby(["match_id", "batsman"]).agg(
        runs_batsman=("runs_batsman", "sum"),
        balls_faced=("ball_number", "count"),
        fours=("runs_batsman", lambda x: (x == 4).sum()),
        sixes=("runs_batsman", lambda x: (x == 6).sum())
    ).reset_index()
    return df

def generate_bowling_stats(df_balls):
    df = df_balls.groupby(["match_id", "bowler"]).agg(
        runs_conceded=("runs_total", "sum"),
        balls_bowled=("ball_number", "count"),
        wickets=("wicket_type", lambda x: x.notna().sum())
    ).reset_index()
    return df

def save_to_db(df_dict, db_path):
    engine = create_engine(f"sqlite:///{db_path}")
    for name, df in df_dict.items():
        df.to_sql(name, con=engine, index=False, if_exists="replace")

def main():
    data_dir = "../data/matches"
    db_path = "../ipl_data.db"

    df_matches, df_balls = process_json_files(data_dir)
    df_matches = format_columns(df_matches)
    df_balls = format_columns(df_balls)

    df_batting = generate_batting_stats(df_balls)
    df_bowling = generate_bowling_stats(df_balls)

    save_to_db({
        "matches": df_matches,
        "match_ball_by_ball": df_balls,
        "batting_stats": df_batting,
        "bowling_stats": df_bowling
    }, db_path)

if __name__ == "__main__":
    main()
