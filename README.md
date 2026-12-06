# Undervisited Radar: Rank the Next Roblox Breakout

![Bounty](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)
![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/galing07/makefun-undervisited-radar/rank.svg)
![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/galing07/makefun-undervisited-radar/reward.svg)

Entry for the make.fun bounty [Undervisited Radar](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) by @erwin-rubiyanto.

`main.py` (Python 3.13, standard library only) reads each snapshot from `/input/<id>.in` and writes a ranked shortlist of breakout candidates to `/output/<id>.out`. It uses a robust trend fit that ignores one-day spikes, projects each eligible game 30 days forward, and returns an empty list when established games indicate a week with no breakout.
