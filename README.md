# Who Owns the Run?

*Using football tracking data to measure how long attackers go without close defensive coverage*

Prepared by **[Eliya Christopher Nandi](https://www.linkedin.com/in/eliyanandi/)**  | PySport Analytics Cup 2.0 

## The question behind the title

As a right winger, I often make a diagonal run between the left-back and the centre-back. Sometimes the left-back stops following me before the centre-back comes close. For a moment, I have room to move even if I never receive the ball.

When I ask **“Who owns the run?”**, I mean **“Who is responsible for following me?”** The tracking data cannot tell me what the defenders agreed to do. It lets me answer a related question. **How long do I go without close coverage as one opponent takes over from another?**

I call that gap **Unclaimed Runner Time (URT)**. In one match between Brisbane Roar and Perth Glory, I found a gap in **46 of 59 selected switches**. Among those 46 gaps, the median was **2 seconds**.

## How I decide whether a runner is covered

There is always a nearest opponent, even if everyone is far away. And two opponents can be equally close while one is catching up and the other is falling behind.

I use SkillCorner tracking data from Australian A-League match 1925299. Every 0.1 seconds of usable tracking, I compare each player on the team with the ball against all 11 opponents.

1. I measure the distance between the runner and each opponent.
2. I use their movement over the last half-second to estimate where both will be half a second later if they keep the same speed and direction.
3. I average their current and predicted distances. If **any opponent averages 2 metres or less**, I count the runner as covered.

For example, 3 metres now and 1 metre later gives an average of 2 metres. An opponent moving away from 3 to 5 metres averages 4 metres.

On the graph, I turn that average distance into a score using `1 / (1 + (distance / 2)²)`. A higher score means closer coverage. **0.50 represents my 2-metre limit.** It does not mean a 50% chance of stopping a pass.

## When the clock runs

Once a runner has close coverage, I start the clock when every opponent falls below 0.50. I stop it when anyone reaches 0.50 again.

- **Delayed handover** — A different opponent takes over after a gap.
- **Seamless handover** — A different opponent has the highest coverage score without a visible gap. URT is zero.
- **Recovery** — The original opponent closes the gap. I count this separately.

## A 2.8-second gap

Follow Brisbane’s Keegan Jelacic, number 23 in blue, from left to right across the three pictures.

![Perth’s number 9 covers Jelacic, a gap opens, then number 20 takes over](figures/handover.png)

At **5.6 seconds**, Perth’s number 9 still covers Jelacic. At **5.7 seconds**, nobody meets the limit. Around **7.2 seconds**, number 20 overtakes number 9 in coverage score. Yet both are still too far away. Number 20 reaches the limit at **8.5 seconds**.

![The white line stays below the yellow coverage limit from 5.7 to 8.5 seconds](figures/timeline.png)

The white line shows the highest score among all 11 opponents. The shaded area marks 28 snapshots below the yellow line. That gives **28 × 0.1 = 2.8 seconds**. Jelacic finished the gap 15.15 metres from where he started.

## Why I kept 59 of 614 possible switches

I used 34,936 of 47,942 snapshots after checking possession, player positions and tracking continuity. I kept runs separate whenever possession changed, tracking stopped or a half ended.

Of 614 possible switches, 594 had complete observations around the switch. I required the same opponent to lead and meet the coverage limit for three consecutive snapshots before the switch, and a different opponent to do so for three afterwards. That left 565.

I wanted to study runs off the ball. I kept 176 switches where the runner averaged at least 3 metres per second across those six snapshots. In 81 cases the runner stayed at least 3 metres from the ball in those snapshots. Limiting gaps to 5 seconds left 63. In four cases the runner came within 3 metres of the ball during the gap, leaving **59**. Goalkeeper and speed checks removed no further cases.

## What a coach can learn

**13 switches showed no visible gap. The other 46 had a gap (78%).** I tried five coverage limits. Different runs qualified each time, and the share with a gap ranged from 65% to 88%. Jelacic’s gap appeared every time, lasting 2.5 to 3.2 seconds.

I would pause the [replay](outputs/Who_Owns_The_Run.mp4) at 7.2 seconds and ask, **could number 20 have stepped towards Jelacic sooner? Who might that have left free?**

Some positions are estimates. One match cannot tell us how common these gaps are across football. A gap alone cannot prove a mistake or an open passing lane. Next, I would ask coaches to identify switches independently and compare their choices with mine.

## Run the analysis

Open the project folder in VS Code with Python 3.12 and the Jupyter extension. In the terminal, run the commands for your system.

**Windows**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Linux or macOS**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Open [submission.ipynb](submission.ipynb), select the Python kernel in `.venv` and click **Run All**. The first run downloads [SkillCorner’s match files](https://github.com/SkillCorner/opendata/tree/master/data/matches/1925299) and recreates both figures and the replay.

## Reuse

Adjust the selection rules in `src/handovers.py`. The [MIT licence](LICENSE.md) covers the code. Keep the downloaded data off GitHub. SkillCorner’s terms apply to those files.
