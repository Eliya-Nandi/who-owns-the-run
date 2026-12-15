import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from kloppy import skillcorner
from mplsoccer import Pitch
from scipy.spatial.distance import cdist

# Visualisation colours
BACKGROUND = "#0B132B"
LINE = "#94A3B8"
ATTACK = "#00D4FF"
DEFENCE = "#FF8C42"
UNCOVERED = "#FF3355"
COVERED = "#22C55E"


from matplotlib.lines import Line2D


def plot_handover(dataset, case, sequence, moments, snapshots):

    # Figure setup
    fig, axes = plt.subplots(1, 3, figsize=(19, 7), facecolor=BACKGROUND)

    fig.subplots_adjust(left=0.025, right=0.975, top=0.78, bottom=0.19, wspace=0.06)

    pitch = Pitch(
        pitch_type="skillcorner",
        pitch_length=105,
        pitch_width=68,
        pitch_color=BACKGROUND,
        line_color="#475569",
        linewidth=1.2,
    )

    titles = [
        "01   BEFORE COVERAGE LOSS",
        "02   LOWEST COVERAGE",
        "03   COVERAGE RESTORED",
    ]

    stage_colors = [COVERED, UNCOVERED, COVERED]

    team = case["Team"]
    runner_no = int(case["Attacker"])

    defenders_no = [int(case["Defender_A"]), int(case["Defender_B"])]

    # Calculate common viewing boundaries
    focus = []

    for state in snapshots:

        selected = state[
            ((state["team"] == team) & (state["jersey"].astype(int) == runner_no))
            | ((state["team"] != team) & state["jersey"].astype(int).isin(defenders_no))
        ]

        focus.append(selected)

    focus = pd.concat(focus)

    xmin = focus["x"].min() - 6
    xmax = focus["x"].max() + 6

    ymin = focus["y"].min() - 7
    ymax = focus["y"].max() + 7

    # Draw each tactical situation
    for ax, (_, moment), state, title, color in zip(
        axes, moments.iterrows(), snapshots, titles, stage_colors
    ):

        pitch.draw(ax=ax)

        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)

        current_idx = int(moment["idx"])

        # Attacker trajectory up to current moment
        trail = sequence[sequence["idx"] <= current_idx]

        ax.plot(
            trail["x"],
            trail["y"],
            linestyle="--",
            linewidth=2.5,
            color=ATTACK,
            alpha=0.85,
            zorder=2,
        )

        # Identify attacker
        attacker = state[
            (state["team"] == team) & (state["jersey"].astype(int) == runner_no)
        ].iloc[0]

        # Strongest covering defender
        defender = state[
            (state["team"] != team)
            & (state["jersey"].astype(int) == int(moment["defender"]))
        ].iloc[0]

        # Coverage connection
        ax.plot(
            [attacker["x"], defender["x"]],
            [attacker["y"], defender["y"]],
            color=color,
            linewidth=3,
            linestyle="-" if moment["covered"] else ":",
            zorder=3,
        )

        # Highlight runner
        ax.scatter(
            attacker["x"],
            attacker["y"],
            s=850,
            facecolors="none",
            edgecolors=color,
            linewidths=2.5,
            zorder=4,
        )

        # Plot players
        for _, player in state.iterrows():

            jersey = int(player["jersey"])

            is_runner = player["team"] == team and jersey == runner_no

            is_defender = player["team"] != team and jersey in defenders_no

            important = is_runner or is_defender

            player_color = ATTACK if player["team"] == team else DEFENCE

            ax.scatter(
                player["x"],
                player["y"],
                s=440 if important else 110,
                color=player_color,
                alpha=1 if important else 0.23,
                edgecolors="white" if important else "none",
                linewidths=1.3,
                zorder=5 if important else 1,
            )

            if important:

                ax.text(
                    player["x"],
                    player["y"],
                    str(jersey),
                    ha="center",
                    va="center",
                    fontsize=10,
                    fontweight="bold",
                    color=BACKGROUND,
                    zorder=6,
                )

        # Ball, if visible within the selected area
        ball = dataset.records[current_idx].ball_coordinates

        if ball is not None:

            ax.scatter(
                ball.x, ball.y, s=90, color="white", edgecolors="black", zorder=7
            )

        # Panel heading
        ax.set_title(title, color=color, fontsize=12, fontweight="bold", pad=15)

        # Time and coverage score
        ax.text(
            0.5,
            0.96,
            f'{moment["time"]:.1f}s   |   ' f'Coverage: {moment["coverage"]:.3f}',
            transform=ax.transAxes,
            ha="center",
            va="top",
            color="white",
            fontsize=11,
            fontweight="bold",
            bbox=dict(
                boxstyle="round,pad=0.45",
                facecolor="#172554",
                edgecolor=color,
                alpha=0.95,
            ),
            zorder=10,
        )

    # Main heading
    fig.text(
        0.5,
        0.945,
        "WHO OWNS THE RUN?",
        fontsize=25,
        fontweight="bold",
        color="white",
        ha="center",
    )

    fig.text(
        0.5,
        0.885,
        "Brisbane #23   |   Perth #9 → #20   |   " "Defensive Handover Analysis",
        fontsize=14,
        color="#CBD5E1",
        ha="center",
    )

    # Legend
    legend = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=ATTACK,
            markersize=11,
            label="Attacking runner",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=DEFENCE,
            markersize=11,
            label="Defenders",
        ),
        Line2D([0], [0], color=COVERED, lw=3, label="Above threshold"),
        Line2D([0], [0], color=UNCOVERED, lw=3, linestyle=":", label="Below threshold"),
        Line2D([0], [0], color=ATTACK, lw=2, linestyle="--", label="Runner trajectory"),
    ]

    fig.legend(
        handles=legend,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.11),
        ncol=5,
        frameon=False,
        labelcolor="white",
        fontsize=11,
    )

    # Main research result
    fig.text(
        0.5,
        0.065,
        f'UNCLAIMED RUNNER TIME: {case["URT"]:.1f} s'
        f'     |     DISPLACEMENT: {case["Displacement_m"]:.2f} m'
        f'     |     SPEED: {case["Speed_kmh"]:.2f} km/h',
        ha="center",
        fontsize=13,
        fontweight="bold",
        color="#FBBF24",
    )

    fig.text(
        0.5,
        0.015,
        "Data: SkillCorner  |  Analytics Cup 2.0  |  " "Eliya Christopher Nandi",
        ha="center",
        color=LINE,
        fontsize=9,
    )

    plt.close(fig)

    return fig


def plot_coverage_timeline(timeline, case, threshold=0.5):

    fig, ax = plt.subplots(figsize=(14, 6.5), facecolor=BACKGROUND)

    ax.set_facecolor(BACKGROUND)

    fig.subplots_adjust(left=0.08, right=0.96, top=0.78, bottom=0.20)

    start = case["Start"]
    end = case["End"]

    # Highlight the coverage gap
    ax.axvspan(start, end, color=UNCOVERED, alpha=0.13, zorder=0)

    # Individual and maximum coverage
    segments = timeline["idx"].diff().ne(1).cumsum()

    for n, (_, segment) in enumerate(timeline.groupby(segments)):

        ax.plot(
            segment["time"],
            segment["Defender_A"],
            color=ATTACK,
            linewidth=3,
            label="Perth #9" if n == 0 else None,
        )

        ax.plot(
            segment["time"],
            segment["Defender_B"],
            color=DEFENCE,
            linewidth=3,
            label="Perth #20" if n == 0 else None,
        )

        ax.plot(
            segment["time"],
            segment["Maximum"],
            color="white",
            linewidth=1.5,
            linestyle="--",
            alpha=0.85,
            label="Best available coverage" if n == 0 else None,
        )

    # Coverage threshold
    ax.axhline(
        threshold,
        color="#FBBF24",
        linewidth=1.8,
        linestyle="--",
        label="Coverage threshold",
    )

    # Vertical boundaries
    for t in [start, end]:

        ax.axvline(t, color=UNCOVERED, linestyle=":", linewidth=1.6, alpha=0.9)

    # URT measurement arrow
    ax.annotate(
        "",
        xy=(end, 0.89),
        xytext=(start, 0.89),
        arrowprops=dict(arrowstyle="<->", color="#FF6078", linewidth=2.2),
    )

    ax.text(
        (start + end) / 2,
        0.94,
        f'UNCLAIMED RUNNER TIME = {case["URT"]:.1f} s',
        color="#FF6078",
        fontsize=13,
        fontweight="bold",
        ha="center",
    )

    # Identify minimum coverage within the gap
    gap = timeline[(timeline["time"] >= start) & (timeline["time"] < end)]

    lowest = gap.loc[gap["Maximum"].idxmin()]

    ax.scatter(
        lowest["time"],
        lowest["Maximum"],
        s=100,
        color=UNCOVERED,
        edgecolors="white",
        linewidth=1.5,
        zorder=8,
    )

    ax.annotate(
        f"Lowest coverage\n" f'{lowest["time"]:.1f}s | {lowest["Maximum"]:.3f}',
        xy=(lowest["time"], lowest["Maximum"]),
        xytext=(0, 55),
        textcoords="offset points",
        ha="center",
        color="white",
        fontsize=10,
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color="white"),
        bbox=dict(boxstyle="round,pad=0.4", facecolor=BACKGROUND, edgecolor=UNCOVERED),
    )

    # Boundary timestamps
    for t in [start, end]:

        ax.text(
            t,
            -0.07,
            f"{t:.1f}s",
            transform=ax.get_xaxis_transform(),
            color="#FF6078",
            fontsize=10,
            fontweight="bold",
            ha="center",
        )

    # Axis formatting
    ax.set_ylim(0, 1.05)

    ax.set_xlim(timeline["time"].min(), timeline["time"].max())

    ax.set_ylabel("Defensive coverage score", color="white", fontsize=12)

    ax.set_xlabel("Match time (seconds)", color="white", fontsize=12, labelpad=25)

    ax.tick_params(colors="#CBD5E1")

    ax.grid(color="white", alpha=0.08)

    for spine in ax.spines.values():
        spine.set_color("#475569")

    # Main title
    fig.text(
        0.5,
        0.94,
        "WHO OWNS THE RUN?",
        fontsize=23,
        fontweight="bold",
        color="white",
        ha="center",
    )

    fig.text(
        0.5,
        0.875,
        "The evolution of defensive coverage | Brisbane #23",
        fontsize=14,
        color="#CBD5E1",
        ha="center",
    )

    # Legend
    fig.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 0.035),
        ncol=4,
        frameon=False,
        labelcolor="white",
        fontsize=11,
    )

    fig.text(
        0.5,
        0.01,
        "Data: SkillCorner  |  Analytics Cup 2.0  |  " "Eliya Christopher Nandi",
        ha="center",
        color=LINE,
        fontsize=9,
    )

    plt.close(fig)

    return fig
