# Who Owns the Run?

*Measuring Defensive Handover Gaps in Football Using Player Tracking Data*

**Eliya Christopher Nandi · PySport Analytics Cup 2.0**

## Abstract

I measured how long an attacking player went without close coverage when one opponent took over from another. In one match between Brisbane Roar and Perth Glory, I found a gap in 46 of 59 selected switches. Among those 46 gaps, the median was 2 seconds. I call this measure **Unclaimed Runner Time (URT)**.

## Introduction

As a right winger, I often make a diagonal run between the left-back and the centre-back. If the left-back stops following me, when should the centre-back take over?

That’s what I mean by **“Who Owns the Run?”** I’m asking which defender is responsible for tracking me as I move between them.

The data can’t tell me what the defenders agreed to do. So I measure the part I can observe. **How long do I have space before either defender gets close enough to cover me?**

## Methods

I use a simple calculation based on where the players are, how fast they’re moving and which way they’re going. It works without training a model or asking anyone to label examples of handovers by hand.

I used SkillCorner tracking data from one Australian A-League match. The data gives up to ten snapshots per second. I could use 34,936 of the 47,942 snapshots after checking possession, player positions and breaks in tracking.

Two opponents can be equally far away while one catches up and the other falls behind. I use the last half-second of movement to estimate where each player will be half a second later if they keep moving the same way.

I average the current and predicted distances. For example, a gap of 3 metres now and 1 metre half a second later gives an average of 2 metres. I chose 2 metres as the limit for close coverage. On the graph, that limit corresponds to a score of 0.50.

The clock starts when the runner loses close coverage. It stops when any opponent gets close enough again. If a different opponent takes over, I count a handover. If the original opponent catches up, I count a recovery separately.

## Results

### One run by Brisbane’s number 23

At 5.7 seconds, Keegan Jelacic pulled clear of Perth’s number 9. At 8.5 seconds, number 20 reached the coverage limit. Jelacic moved **15.15 metres in those 2.8 seconds**.

![Three snapshots of Jelacic moving between Perth numbers 9 and 20](figures/handover.png)

The white line follows the best coverage from any opponent. The shaded area shows how long that line stayed below the yellow limit.

![Jelacic’s coverage gap from 5.7 to 8.5 seconds](figures/timeline.png)

### How often did a gap appear?

I found 614 possible switches. I kept 59 after checking movement, distance from the ball and how consistently each opponent provided coverage. The [notebook](submission.ipynb) explains every selection rule.

Of those 59 switches, 13 showed no visible gap. I tried five coverage limits. The share of selected switches with a gap ranged from 64.65% to 87.88%. The number of qualifying switches changed too. Jelacic’s gap appeared at every setting and lasted between 2.5 and 3.2 seconds.

## Conclusion and next steps

A coach could pause the [replay](outputs/Who_Owns_The_Run.mp4) and ask whether number 20 could have moved sooner. Who else might have been free if he had?

The tracking data includes estimated positions and cannot reveal the coach’s instructions. I would next ask coaches to identify handovers independently and compare their choices with the moments the code finds.

## How to reproduce the analysis

Extract the whole project. Open the folder containing `submission.ipynb` in VS Code with the Jupyter extension. Use Python 3.12. Open a terminal in that folder.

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

Open `submission.ipynb`, choose the Python interpreter inside `.venv` as the kernel and click **Run All**. The first run needs internet access to download the match details and tracking file for [SkillCorner match 1925299](https://github.com/SkillCorner/opendata/tree/master/data/matches/1925299). The notebook recreates both figures and the silent replay.

Keep the data folder out of Git. SkillCorner’s terms apply to the data. The MIT licence covers the project code. Other analysts can reuse the handover detector and adjust its settings in `src/handovers.py`.

## Acknowledgements

Thanks to SkillCorner and PySport. Kloppy reads the match files. NumPy, pandas and SciPy handle the calculations. Matplotlib and mplsoccer draw the pitch and graph. Imageio-ffmpeg saves the video.
