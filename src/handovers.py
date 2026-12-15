import pandas as pd
import numpy as np


def detect_full_events(history, threshold=0.5):

    df = history.sort_values(["attacker_id", "idx"]).copy()

    # Identify continuous sequences
    breaks = (
        df["attacker_id"].ne(df["attacker_id"].shift())
        | df["period"].ne(df["period"].shift())
        | df["team"].ne(df["team"].shift())
        | df["idx"].diff().ne(1)
        | ~np.isclose(df["time"].diff(), 0.1)
    )

    df["segment"] = breaks.cumsum()

    # Retain effectively covered observations
    covered = df[df["coverage"] >= threshold].copy()

    grouped = covered.groupby("segment")

    # Previous effectively covered observation
    covered["Previous_idx"] = grouped["idx"].shift()
    covered["Previous_time"] = grouped["time"].shift()

    covered["Previous_defender"] = grouped["defender_id"].shift()

    covered["Defender_A"] = grouped["defender"].shift()

    covered = covered.dropna(subset=["Previous_idx"]).copy()

    # Calculate duration of intervening gap
    covered["Gap_seconds"] = (
        (covered["idx"] - covered["Previous_idx"] - 1) * 0.1
    ).round(2)

    # Identify changes of defender
    changed = covered["defender_id"] != covered["Previous_defender"]

    gap = covered["Gap_seconds"] > 0

    # Classify events
    covered["Type"] = np.select(
        [changed & ~gap, changed & gap, ~changed & gap],
        ["Seamless", "Delayed", "Recovery"],
        default="Continuous",
    )

    # Remove unchanged continuous coverage
    events = covered[covered["Type"] != "Continuous"].copy()

    events["Start"] = (events["Previous_time"] + 0.1).round(2)

    events["Start_idx"] = (events["Previous_idx"] + 1).astype(int)

    events = events.rename(
        columns={
            "team": "Team",
            "period": "Period",
            "attacker_id": "Attacker_ID",
            "attacker": "Attacker",
            "defender": "Defender_B",
            "time": "End",
            "idx": "End_idx",
        }
    )

    events["URT"] = events["Gap_seconds"].where(events["Type"] != "Recovery")

    return events[
        [
            "Team",
            "Period",
            "Attacker_ID",
            "Attacker",
            "Defender_A",
            "Defender_B",
            "Start",
            "End",
            "Start_idx",
            "End_idx",
            "Gap_seconds",
            "URT",
            "Type",
        ]
    ].reset_index(drop=True)


def extract_event_features(events, history, stability=3):

    # Organise observations by player
    player_history = {
        pid: group.set_index("idx").sort_index()
        for pid, group in history.groupby("attacker_id")
    }

    results = []

    for row in events.itertuples():

        player = player_history[row.Attacker_ID]

        start = int(row.Start_idx)
        end = int(row.End_idx)

        # Covered observations immediately before and after
        before = player.reindex(range(start - stability, start))

        after = player.reindex(range(end, end + stability))

        context = pd.concat([before, after])

        # Verify continuous observation availability
        if context["coverage"].isna().any():
            continue

        if (
            not context["period"].eq(row.Period).all()
            or not context["team"].eq(row.Team).all()
        ):
            continue

        # Check temporal consistency
        expected_times = row.End + (context.index.to_numpy() - end) * 0.1

        if not np.allclose(
            context["time"].to_numpy(), expected_times, atol=1e-6, rtol=0
        ):
            continue

        # Stable coverage by the same defender
        stable_before = before["defender_id"].nunique() == 1 and before["covered"].all()

        stable_after = after["defender_id"].nunique() == 1 and after["covered"].all()

        # Complete movement including the coverage gap
        episode = player.loc[start - stability : end + stability - 1]

        results.append(
            {
                "Event_ID": row.Index,
                "Stable": stable_before and stable_after,
                "Run_speed": context["speed"].mean(),
                "Speed_kmh": context["speed"].mean() * 3.6,
                "Min_ball_distance": context["ball_distance"].min(),
                "Episode_ball_distance": episode["ball_distance"].min(),
                "Peak_speed": episode["speed"].max(),
                "Extreme_speed": episode["speed"].max() > 10,
            }
        )

    features = pd.DataFrame(results).set_index("Event_ID")

    return events.join(features, how="inner")


def filter_handovers(events, min_speed=3.0, min_ball_distance=3.0, max_urt=5.0):

    selected = events[
        events["Stable"]
        & (events["Run_speed"] >= min_speed)
        & (events["Min_ball_distance"] >= min_ball_distance)
        & (events["URT"] <= max_urt)
        & (~events["Extreme_speed"])
    ].copy()

    return selected.reset_index(drop=True)


def remove_goalkeepers(events, goalkeepers):

    events = events.copy()

    gk_ids = set(goalkeepers["player_id"])

    # Identify attacking goalkeepers
    attacking_gk = events["Attacker_ID"].astype(str).isin(gk_ids)

    # Identify opposing goalkeepers
    defending_gk = pd.Series(False, index=events.index)

    for _, gk in goalkeepers.iterrows():

        defending_gk |= events["Team"].ne(gk["team"]) & (
            events["Defender_A"].eq(gk["jersey"])
            | events["Defender_B"].eq(gk["jersey"])
        )

    return events[~(attacking_gk | defending_gk)].copy()


def selection_sensitivity(enriched, goalkeepers, speed=3.0, distance=3.0, max_urt=5.0):

    sample = filter_handovers(
        enriched, min_speed=speed, min_ball_distance=distance, max_urt=max_urt
    )

    sample = remove_goalkeepers(sample, goalkeepers)

    sample = sample[sample["Episode_ball_distance"] >= distance]

    delayed = sample[sample["Type"] == "Delayed"]

    return {
        "Events": len(sample),
        "Delayed": len(delayed),
        "Seamless": len(sample) - len(delayed),
        "Delayed_pct": (100 * len(delayed) / len(sample) if len(sample) else np.nan),
        "Median_URT": delayed["URT"].median(),
    }


def full_threshold_analysis(history, goalkeepers, threshold):

    data = history.copy()

    # Update coverage status consistently
    data["covered"] = data["coverage"] >= threshold

    # Detect events
    events = detect_full_events(data, threshold=threshold)

    # Retain handovers
    handovers = events[events["Type"].isin(["Seamless", "Delayed"])].copy()

    # Extract movement characteristics
    enriched_events = extract_event_features(handovers, data)

    # Apply selection criteria
    selected = filter_handovers(
        enriched_events, min_speed=3.0, min_ball_distance=3.0, max_urt=5.0
    )

    # Remove goalkeeper involvement
    selected = remove_goalkeepers(selected, goalkeepers)

    # Require off-ball separation
    selected = selected[selected["Episode_ball_distance"] >= 3]

    delayed = selected[selected["Type"] == "Delayed"]

    # Check original case study
    original = selected[
        (selected["Attacker_ID"].astype(str) == "560986")
        & (selected["Period"] == 1)
        & (selected["Defender_A"].astype(int) == 9)
        & (selected["Defender_B"].astype(int) == 20)
        & (selected["Start"] < 8.5)
        & (selected["End"] > 5.7)
    ]

    return {
        "Threshold": threshold,
        "Effective_distance": (2 * np.sqrt(1 / threshold - 1)),
        "Total": len(selected),
        "Seamless": len(selected) - len(delayed),
        "Delayed": len(delayed),
        "Delayed_pct": (
            100 * len(delayed) / len(selected) if len(selected) else np.nan
        ),
        "Mean_URT": delayed["URT"].mean(),
        "Median_URT": delayed["URT"].median(),
        "Case_retained": not original.empty,
        "Case_URT": (original["URT"].max() if not original.empty else np.nan),
    }
