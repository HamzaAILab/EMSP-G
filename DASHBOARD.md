# EMSP-G dashboard

Follow the [environment setup](README.md#running-the-dashboard). In VS Code open the folder containing config.yaml, select the .venv Python interpreter and choose **EMSP-G - Open dashboard** under Run and Debug. Press F5. Alternatively run `python dashboard.py` with the environment active. Copy the printed local address if the browser does not open. The server listens on 127.0.0.1. To choose a port manually use `python dashboard.py --no-browser --port 8765`.

## Compare search strategies

1. Choose a problem family. Each selection loads 20 cases from [the synthetic pilot](data/pilot.csv) and resets the controls. **Published Figure 1** opens the original article graphic separately.
2. Choose 1–20 cases, a generation seed, a sweep cap and a backtrack limit. **Run** generates a shared set of cases, then executes every applicable method. The default time limit is 10 seconds per trial. Rostering may take several seconds.
3. **Export CSV** saves the displayed trials and their settings. **Load pilot** returns to the bundled measurements. Fresh experiments stay in memory until replaced or the page closes.

## Reading the results

- **Verified trials** counts solver runs whose assignments satisfied every constraint. **Solved at root** counts distinct instances solved before a branching decision.
- **Median time** includes propagation, probe calculations and verification. **Backtracks** count failed search branches. Failed hypothetical probes appear separately.
- **Sweep cap** counts decisions that reached the maximum before the convergence criterion was met. A single sweep cannot establish convergence.
- EMSP estimates joker support by intersecting the domains left by all concrete probes. Shared marginal values can miss correlations. IBS uses probing. G1 proxy ranks concrete variable-value pairs and is distinct from the paper's EMBP. MaxSD requires structured constraints here.

## Batch experiments

From the project root, run `python -m pytest -q` for the test suite, `python test_pipeline.py` for a smoke experiment or `python -m src.train --suite pilot` for the complete pilot. The latter writes raw and cumulative CSV files, eight-panel PNG and PDF plots, settings, instances and checkpoints under results/pilot. Use a different output directory with `--out results/new` for fresh timings. The engine enumerates small constraint relations, so keep the dimensions in config.yaml modest.
