from matplotlib.animation import FuncAnimation
from .visualisation import (
    plt,
    np,
    pd,
    Pitch,
    BACKGROUND,
    LINE,
    ATTACK,
    DEFENCE,
    COVERED,
    UNCOVERED,
)
from .coverage import defensive_coverage


def animate_handover(dataset, timeline, animation_frames, case):

    # ==========================================
    # 1. Figure configuration
    # ==========================================

    fig = plt.figure(figsize=(13, 9), facecolor=BACKGROUND)

    gs = fig.add_gridspec(
        2,
        1,
        height_ratios=[2.5, 1],
        left=0.09,
        right=0.94,
        top=0.84,
        bottom=0.16,
        hspace=0.20,
    )

    ax = fig.add_subplot(gs[0])
    graph = fig.add_subplot(gs[1])

    pitch = Pitch(
        pitch_type="skillcorner",
        pitch_length=105,
        pitch_width=68,
        pitch_color=BACKGROUND,
        line_color="#475569",
        linewidth=1.3,
    )

    pitch.draw(ax=ax)

    # ==========================================
    # 2. Case study information
    # ==========================================

    team = case["Team"]

    runner_no = int(case["Attacker"])
    defender_a = int(case["Defender_A"])
    defender_b = int(case["Defender_B"])

    start = float(case["Start"])
    end = float(case["End"])

    timeline = timeline.reset_index(drop=True)

    # ==========================================
    # 3. Common viewing boundaries
    # ==========================================

    focus = []

    for state in animation_frames.values():

        selected = state[
            ((state["team"] == team) & (state["jersey"].astype(int) == runner_no))
            | (
                (state["team"] != team)
                & state["jersey"].astype(int).isin([defender_a, defender_b])
            )
        ]

        focus.append(selected)

    focus = pd.concat(focus)

    ax.set_xlim(focus["x"].min() - 6, focus["x"].max() + 6)

    ax.set_ylim(focus["y"].min() - 5, focus["y"].max() + 5)

    # ==========================================
    # 4. Main headings
    # ==========================================

    fig.text(
        0.5,
        0.956,
        "WHO OWNS THE RUN?",
        color="white",
        fontsize=25,
        fontweight="bold",
        ha="center",
    )

    fig.text(
        0.5,
        0.91,
        "Keegan Jelacic #23   |   Perth #9 → #20",
        color="#CBD5E1",
        fontsize=14,
        ha="center",
    )

    clock = fig.text(0.12, 0.86, "", color="white", fontsize=13, fontweight="bold")

    status = fig.text(0.5, 0.86, "", ha="center", fontsize=14, fontweight="bold")

    counter = fig.text(
        0.90, 0.86, "", color="#FBBF24", ha="right", fontsize=15, fontweight="bold"
    )

    # ==========================================
    # 5. Background players
    # ==========================================

    other_attackers = ax.scatter([], [], s=120, color=ATTACK, alpha=0.22, zorder=2)

    other_defenders = ax.scatter([], [], s=120, color=DEFENCE, alpha=0.22, zorder=2)

    # ==========================================
    # 6. Highlighted players
    # ==========================================

    runner_dot = ax.scatter(
        [], [], s=480, color=ATTACK, edgecolors="white", linewidths=1.5, zorder=6
    )

    defender_dots = ax.scatter(
        [], [], s=440, color=DEFENCE, edgecolors="white", linewidths=1.5, zorder=6
    )

    ring = ax.scatter(
        [], [], s=950, facecolors="none", edgecolors=COVERED, linewidths=3, zorder=5
    )

    ball_dot = ax.scatter([], [], s=100, color="white", edgecolors="black", zorder=8)

    # Player jersey labels
    labels = [
        ax.text(
            0,
            0,
            "",
            ha="center",
            va="center",
            color=BACKGROUND,
            fontsize=10,
            fontweight="bold",
            zorder=9,
        )
        for _ in range(3)
    ]

    # ==========================================
    # 7. Coverage connection and trajectory
    # ==========================================

    (connection,) = ax.plot([], [], color=COVERED, linewidth=3, zorder=3)

    (trail,) = ax.plot(
        [], [], color=ATTACK, linewidth=2.5, linestyle="--", alpha=0.85, zorder=3
    )

    runner_path = []

    for idx in timeline["idx"]:

        state = animation_frames[int(idx)]

        player = state[
            (state["team"] == team) & (state["jersey"].astype(int) == runner_no)
        ].iloc[0]

        runner_path.append([player["x"], player["y"]])

    runner_path = np.array(runner_path)

    # ==========================================
    # 8. Dynamic coverage graph
    # ==========================================

    graph.set_facecolor(BACKGROUND)

    graph.axvspan(start, end, color=UNCOVERED, alpha=0.13)

    graph.plot(
        timeline["time"],
        timeline["Defender_A"],
        color=ATTACK,
        linewidth=2.5,
        label=f"Perth #{defender_a}",
    )

    graph.plot(
        timeline["time"],
        timeline["Defender_B"],
        color=DEFENCE,
        linewidth=2.5,
        label=f"Perth #{defender_b}",
    )

    graph.plot(
        timeline["time"],
        timeline["Maximum"],
        color="white",
        linewidth=1.4,
        linestyle="--",
        label="Best coverage",
    )

    graph.axhline(
        0.5, color="#FBBF24", linestyle="--", linewidth=1.5, label="Threshold"
    )

    # Coverage gap boundaries
    for boundary in [start, end]:

        graph.axvline(
            boundary, color=UNCOVERED, linestyle=":", linewidth=1.2, alpha=0.8
        )

    # Moving time indicator
    cursor = graph.axvline(timeline["time"].min(), color="white", linewidth=2, zorder=7)

    # Moving coverage marker
    live_score = graph.scatter(
        [], [], s=110, edgecolors="white", linewidths=1.5, zorder=8
    )

    graph.set_ylim(0, 1.05)

    graph.set_xlim(timeline["time"].min(), timeline["time"].max())

    graph.set_ylabel("Coverage score", color="white", fontsize=11)

    graph.set_xlabel("Match time (seconds)", color="white", fontsize=11)

    graph.tick_params(colors="white")

    graph.grid(color="white", alpha=0.08)

    for spine in graph.spines.values():

        spine.set_color("#475569")

    graph.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.30),
        ncol=4,
        frameon=False,
        labelcolor="white",
        fontsize=10,
    )

    # Data attribution
    fig.text(
        0.5,
        0.015,
        "Data: SkillCorner  |  Analytics Cup 2.0  |  Eliya Christopher Nandi",
        color=LINE,
        fontsize=9,
        ha="center",
    )

    # ==========================================
    # 9. Animation update function
    # ==========================================

    def update(k):

        row = timeline.iloc[k]

        idx = int(row["idx"])
        t = float(row["time"])

        state = animation_frames[idx]

        attackers_now = state[state["team"] == team]

        defenders_now = state[state["team"] != team]

        # Identify the three principal players
        runner = attackers_now[attackers_now["jersey"].astype(int) == runner_no].iloc[0]

        d1 = defenders_now[defenders_now["jersey"].astype(int) == defender_a].iloc[0]

        d2 = defenders_now[defenders_now["jersey"].astype(int) == defender_b].iloc[0]

        # ======================================
        # 10. Update background players
        # ======================================

        other_attackers.set_offsets(
            attackers_now[attackers_now["jersey"].astype(int) != runner_no][
                ["x", "y"]
            ].to_numpy()
        )

        other_defenders.set_offsets(
            defenders_now[
                ~defenders_now["jersey"].astype(int).isin([defender_a, defender_b])
            ][["x", "y"]].to_numpy()
        )

        # ======================================
        # 11. Update principal players
        # ======================================

        runner_dot.set_offsets([[runner["x"], runner["y"]]])

        defender_dots.set_offsets([[d1["x"], d1["y"]], [d2["x"], d2["y"]]])

        ring.set_offsets([[runner["x"], runner["y"]]])

        # ======================================
        # 12. Dynamic jersey labels
        # ======================================

        highlighted = [runner, d1, d2]

        positions = np.array([[p["x"], p["y"]] for p in highlighted], dtype=float)

        for i, (label, player) in enumerate(zip(labels, highlighted)):

            nearby = any(
                np.linalg.norm(positions[i] - positions[j]) < 2.0
                for j in range(3)
                if j != i
            )

            x, y = positions[i]

            if nearby:

                offsets = [(0, 1.65), (-1.25, -1.35), (1.25, -1.35)]

                dx, dy = offsets[i]

                label.set_position((x + dx, y + dy))

                label.set_color("white")

                label.set_bbox(
                    dict(
                        boxstyle="round,pad=0.25",
                        facecolor=BACKGROUND,
                        edgecolor=ATTACK if i == 0 else DEFENCE,
                        linewidth=1.2,
                        alpha=0.95,
                    )
                )

            else:

                label.set_position((x, y))
                label.set_color(BACKGROUND)
                label.set_bbox(None)

            label.set_text(str(int(player["jersey"])))

        # ======================================
        # 13. Update ball position
        # ======================================

        ball = dataset.records[idx].ball_coordinates

        if ball is not None:

            ball_dot.set_offsets([[ball.x, ball.y]])

        else:

            ball_dot.set_offsets(np.empty((0, 2)))

        # ======================================
        # 14. Determine strongest defender
        # ======================================

        A = attackers_now[attackers_now["jersey"].astype(int) == runner_no]

        scores, _, _ = defensive_coverage(A, defenders_now)

        best = defenders_now.iloc[np.argmax(scores[0])]

        # ======================================
        # 15. Dynamic coverage state
        # ======================================

        score = float(row["Maximum"])

        is_covered = score >= 0.5

        color = COVERED if is_covered else UNCOVERED

        ring.set_edgecolor(color)

        connection.set_data([runner["x"], best["x"]], [runner["y"], best["y"]])

        connection.set_color(color)

        connection.set_linestyle("-" if is_covered else ":")

        # Update movement trajectory
        trail.set_data(runner_path[: k + 1, 0], runner_path[: k + 1, 1])

        # ======================================
        # 16. Live match information
        # ======================================

        clock.set_text(f"TIME  {t:.1f} s")

        elapsed_urt = np.clip(t - start, 0, end - start)

        counter.set_text(f"URT  {elapsed_urt:.1f} s")

        if t < start:

            message = "COVERED"

        elif t < end:

            message = "UNCLAIMED"

        else:

            message = "COVERAGE RESTORED"

        status.set_text(f"{message}   |   {score:.3f}")

        status.set_color(color)

        # ======================================
        # 17. Synchronised coverage graph
        # ======================================

        cursor.set_xdata([t, t])

        live_score.set_offsets([[t, score]])

        live_score.set_facecolor(color)

    # ==========================================
    # 18. Create animation
    # ==========================================

    animation = FuncAnimation(
        fig, update, frames=len(timeline), interval=200, repeat=True, blit=False
    )

    plt.close(fig)

    return animation
