
import json

def extract_match_info(match):
    try:
        info = match["info"]
        return {
            "match_id": info.get("match_id", None),
            "season": info.get("dates", [""])[0][:4],
            "city": info.get("city", None),
            "venue": info.get("venue", None),
            "teams": " vs ".join(info.get("teams", [])),
            "winner": info.get("outcome", {}).get("winner", None),
            "result": info.get("outcome", {}).get("result", None),
            "toss_winner": info.get("toss", {}).get("winner", None),
            "toss_decision": info.get("toss", {}).get("decision", None),
        }
    except Exception as e:
        print("Error in extract_match_info:", e)
        return None

def extract_ball_data(match):
    try:
        match_id = match["info"].get("match_id", None)
        deliveries_data = []
        for inning in match.get("innings", []):
            for inning_name, deliveries in inning.items():
                for delivery in deliveries:
                    for key, val in delivery.items():
                        over, ball = map(int, key.split("."))
                        row = {
                            "match_id": match_id,
                            "inning": inning_name,
                            "over": over,
                            "ball_in_over": ball,
                            "batsman": val.get("batsman"),
                            "non_striker": val.get("non_striker"),
                            "bowler": val.get("bowler"),
                            "runs_batsman": val.get("runs", {}).get("batsman", 0),
                            "runs_extras": val.get("runs", {}).get("extras", 0),
                            "runs_total": val.get("runs", {}).get("total", 0),
                            "wicket_type": val.get("wicket", {}).get("kind") if "wicket" in val else None,
                            "player_dismissed": val.get("wicket", {}).get("player_out") if "wicket" in val else None,
                            "extras_type": list(val.get("extras", {}).keys())[0] if "extras" in val else None
                        }
                        deliveries_data.append(row)
        return deliveries_data
    except Exception as e:
        print("Error in extract_ball_data:", e)
        return []
