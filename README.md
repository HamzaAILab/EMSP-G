# EMSP-G — Expectation Maximization Survey Propagation

**Hamza AI Lab** · Mohamed Hamza Ibrahim

## Overview & Abstract

[A Generic Search Heuristic Based on Survey Propagation to Solve CSPs](https://www.cs.ox.ac.uk/standa.zivny/publications/DP12Proceedings.pdf#page=77) by Mohamed Ibrahim, Christopher Pal and Gilles Pesant appeared in the *CP Doctoral Programme 2012* proceedings, pp. 73–78.

**Abstract**

How should a constraint solver choose which variable to assign next? EMSP-G estimates both the support for each possible value and the freedom a variable retains across solutions. The latter estimate is the **joker bias**. EMSP-Max chooses the variable with the highest joker bias, while EMSP-Min chooses the one with the lowest. Both try the most strongly supported value first. The study compares these strategies across four families of constraint satisfaction problems.

## Experimental Results & Key Figures

[Section 4 of the paper](https://www.cs.ox.ac.uk/standa.zivny/publications/DP12Proceedings.pdf#page=81) compares EMSP-Max and EMSP-Min with DomWDeg, IBS, MaxSD, RndVarVal and EMBP. Figure 1 shows the percentage of instances solved as the backtrack budget (left) and time budget (right) increase. Click the figure to enlarge it.

<table>
<thead><tr><th width="55%">Published figure</th><th width="45%">Experiment and main published findings</th></tr></thead>
<tbody><tr>
<td width="55%" align="center"><strong>Figure 1 · Search performance</strong><br><a href="docs/published-figure-1.png"><img src="docs/published-figure-1.png" width="450" alt="Eight published plots comparing solved instances by backtrack and time budgets"></a></td>
<td width="45%" valign="top"><strong>Nonogram and Multi-Knapsack</strong><br><br>Both EMSP strategies were competitive with generic search heuristics on these binary problems.<br><br><strong>Random CSP</strong><br><br>The two EMSP strategies achieved the highest solved percentages on non-binary domains. MaxSD was excluded from this comparison.<br><br><strong>Rostering</strong><br><br>Performance was close to random branching. The authors attribute this to AllDifferent constraints limiting joker states.</td>
</tr></tbody></table>

## Running the Dashboard

The interactive dashboard compares search time, backtracks and branching decisions on synthetic CSPs. Install [Python 3.12](https://www.python.org/downloads/) and download or clone the repository.

```bash
git clone https://github.com/HamzaAILab/EMSP-G.git
cd EMSP-G
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe dashboard.py
```

**Linux or macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python dashboard.py
```


The dashboard opens in your browser with the Multi-Knapsack pilot results. Choose a problem family, adjust the search settings and select **Run**. Use **Export CSV** to save trial-level results. Keep the terminal open and press **Ctrl+C** to stop the server.

[![EMSP-G dashboard with Multi-Knapsack results](docs/dashboard.png)](docs/dashboard.png)

See [DASHBOARD.md](DASHBOARD.md) for VS Code instructions and metric definitions.

## How to Cite

Ibrahim, M., Pal, C., & Pesant, G. (2012). A generic search heuristic based on survey propagation to solve CSPs. *CP Doctoral Programme 2012*, 73–78. [Proceedings](https://www.cs.ox.ac.uk/standa.zivny/publications/DP12Proceedings.pdf#page=77)

```bibtex
@inproceedings{ibrahim2012emsp,
  author = {Ibrahim, Mohamed and Pal, Christopher and Pesant, Gilles},
  title = {A Generic Search Heuristic Based on Survey Propagation to Solve {CSPs}},
  booktitle = {CP Doctoral Programme 2012},
  year = {2012},
  pages = {73--78},
  url = {https://www.cs.ox.ac.uk/standa.zivny/publications/DP12Proceedings.pdf#page=77}
}
```
