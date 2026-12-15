import pandas as pd
import numpy as np
from scipy.spatial.distance import cdist


def get_player_states(dataset, idx, window=5):

    if idx < window or window < 1:
        raise ValueError("Invalid frame index or window.")

    current = dataset.records[idx]
    previous = dataset.records[idx - window]

    dt = (current.timestamp - previous.timestamp).total_seconds()

    if dt <= 0 or current.period != previous.period:
        raise ValueError("Invalid time interval.")

    players = []

    for player, data in current.players_data.items():

        old_data = previous.players_data.get(player)

        if data.coordinates is None or old_data is None or old_data.coordinates is None:
            continue

        x, y = data.coordinates.x, data.coordinates.y

        vx = (x - old_data.coordinates.x) / dt
        vy = (y - old_data.coordinates.y) / dt

        players.append(
            {
                "player_id": player.player_id,
                "team": player.team.name,
                "jersey": player.jersey_no,
                "x": x,
                "y": y,
                "vx": vx,
                "vy": vy,
                "speed": np.hypot(vx, vy),
            }
        )

    return pd.DataFrame(players)


def defensive_coverage(attackers, defenders, horizon=0.5, radius=2.0):

    # Current positions
    A = attackers[["x", "y"]].to_numpy()
    D = defenders[["x", "y"]].to_numpy()

    # Player velocities
    Va = attackers[["vx", "vy"]].to_numpy()
    Vd = defenders[["vx", "vy"]].to_numpy()

    # Current distances
    current_dist = cdist(A, D)

    # Projected positions
    A_future = A + horizon * Va
    D_future = D + horizon * Vd

    # Projected distances
    projected_dist = cdist(A_future, D_future)

    # Effective defensive distance
    effective_dist = (current_dist + projected_dist) / 2

    # Dynamic defensive coverage score
    coverage = 1 / (1 + (effective_dist / radius) ** 2)

    return coverage, current_dist, projected_dist


def build_full_history(dataset, horizon=0.5, radius=2.0, window=5, threshold=0.5):

    frames = dataset.records
    rows = []

    # Beginning of continuous tracking
    continuous_start = 0

    for idx, frame in enumerate(frames):

        if idx == 0:
            continue

        previous = frames[idx - 1]

        dt_frame = (frame.timestamp - previous.timestamp).total_seconds()

        # Identify tracking interruptions
        if frame.period.id != previous.period.id or not np.isclose(dt_frame, 0.1):
            continuous_start = idx

        # Require a complete velocity window
        if idx - continuous_start < window:
            continue

        # Require identified possession
        if frame.ball_owning_team is None:
            continue

        old = frames[idx - window]

        dt = (frame.timestamp - old.timestamp).total_seconds()

        team = frame.ball_owning_team.name

        players = []
        positions = []
        velocities = []

        for player, data in frame.players_data.items():

            old_data = old.players_data.get(player)

            if (
                old_data is None
                or data.coordinates is None
                or old_data.coordinates is None
            ):
                continue

            x = data.coordinates.x
            y = data.coordinates.y

            vx = (x - old_data.coordinates.x) / dt
            vy = (y - old_data.coordinates.y) / dt

            players.append(player)
            positions.append([x, y])
            velocities.append([vx, vy])

        # Require complete player information
        if len(players) != 22:
            continue

        P = np.asarray(positions, dtype=float)
        V = np.asarray(velocities, dtype=float)

        if not (np.isfinite(P).all() and np.isfinite(V).all()):
            continue

        # Separate attacking and defending players
        attack_mask = np.array([p.team.name == team for p in players])

        a_idx = np.flatnonzero(attack_mask)
        d_idx = np.flatnonzero(~attack_mask)

        if len(a_idx) != 11 or len(d_idx) != 11:
            continue

        # Current and projected positions
        future = P + horizon * V

        current_dist = cdist(P[a_idx], P[d_idx])

        projected_dist = cdist(future[a_idx], future[d_idx])

        # Dynamic defensive coverage
        effective_dist = (current_dist + projected_dist) / 2

        scores = 1 / (1 + (effective_dist / radius) ** 2)

        best = np.argmax(scores, axis=1)

        # Ball proximity
        ball = frame.ball_coordinates

        if ball is not None:

            ball_dist = np.linalg.norm(P[a_idx] - [ball.x, ball.y], axis=1)

        else:
            ball_dist = np.full(len(a_idx), np.nan)

        speeds = np.linalg.norm(V[a_idx], axis=1)

        for i, a in enumerate(a_idx):

            attacker = players[a]
            defender = players[d_idx[best[i]]]

            score = scores[i, best[i]]

            rows.append(
                (
                    idx,
                    frame.frame_id,
                    frame.period.id,
                    frame.timestamp.total_seconds(),
                    team,
                    attacker.player_id,
                    attacker.jersey_no,
                    defender.player_id,
                    defender.jersey_no,
                    P[a, 0],
                    P[a, 1],
                    speeds[i],
                    ball_dist[i],
                    score,
                    score >= threshold,
                )
            )

    return pd.DataFrame(
        rows,
        columns=[
            "idx",
            "frame",
            "period",
            "time",
            "team",
            "attacker_id",
            "attacker",
            "defender_id",
            "defender",
            "x",
            "y",
            "speed",
            "ball_distance",
            "coverage",
            "covered",
        ],
    )


def get_coverage_timeline(dataset, case, history, padding=10):

    records = []

    start = max(5, int(case["Start_idx"]) - padding)
    end = min(len(dataset.records) - 1, int(case["End_idx"]) + padding)

    runner_id = str(case["Attacker_ID"])
    team = case["Team"]

    valid = history[
        (history["attacker_id"].astype(str) == runner_id)
        & history["idx"].between(start, end)
    ]

    for idx in valid["idx"]:

        idx = int(idx)

        frame = dataset.records[idx]
        states = get_player_states(dataset, idx)

        # Selected attacker
        A = states[states["player_id"].astype(str) == runner_id].reset_index(drop=True)

        # All opposing players
        D = states[states["team"] != team].reset_index(drop=True)

        if A.empty or D.empty:
            continue

        scores, _, _ = defensive_coverage(A, D)

        # Retrieve the two principal defenders
        d1 = D.index[D["jersey"].astype(int) == int(case["Defender_A"])]

        d2 = D.index[D["jersey"].astype(int) == int(case["Defender_B"])]

        if len(d1) == 0 or len(d2) == 0:
            continue

        records.append(
            {
                "idx": idx,
                "time": frame.timestamp.total_seconds(),
                "Defender_A": scores[0, d1[0]],
                "Defender_B": scores[0, d2[0]],
                "Maximum": scores[0].max(),
            }
        )

    return pd.DataFrame(records)
