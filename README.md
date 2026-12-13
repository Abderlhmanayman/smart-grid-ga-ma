# GridLab – Smart Grid Energy Load Balancing
### Genetic Algorithm (GA) & Memetic Algorithm (MA)

**Course:** Artificial Intelligence (AI310 / CS361)  
**Semester:** Fall 2026 – 2026/2027  
**University:** Capital University – Faculty of Computing and Artificial Intelligence  
**Project:** Project 20

---

## 1. Project Overview

GridLab is an intelligent household energy management system that optimizes appliance operating schedules over a 24-hour period.

The project addresses the Demand-Side Management (DSM) problem by determining when household appliances should operate to reduce electricity costs, utilize solar energy, and minimize peak grid demand while respecting appliance operating constraints.

The system considers:

- Dynamic hourly electricity prices.
- Solar energy generation.
- Appliance power consumption and operating duration.
- User-defined operating time windows.
- Fixed household electricity load.
- Grid electricity consumption and estimated CO₂ emissions.

Two optimization algorithms are implemented and evaluated:

1. **Genetic Algorithm (GA):** Uses evolutionary operations to search for optimized appliance schedules.
2. **Memetic Algorithm (MA):** Extends GA by incorporating Local Search to improve candidate schedules.

A baseline scheduling strategy is also used to evaluate the effectiveness of both algorithms.

---

## 2. Main Features

- 24-hour scheduling with hourly time slots.
- Five predefined energy scenarios.
- Dynamic electricity pricing.
- Summer and winter solar generation profiles.
- No-solar and dual-EV stress-test scenarios.
- Configurable appliance profiles and operating constraints.
- Fixed and flexible appliance scheduling.
- Genetic Algorithm optimization.
- Memetic Algorithm with Local Search.
- Random and Sobol population initialization.
- Configurable optimization parameters.
- Baseline, GA, and MA performance comparison.
- Multiple independent experimental runs.
- Fitness convergence analysis.
- Electricity cost, peak grid demand, and CO₂ calculations.
- Interactive Streamlit graphical interface.
- CSV export for schedules, comparisons, and experiments.
- Automated result visualization.

---

## 3. Optimization Algorithms

### 3.1 Genetic Algorithm (GA)

The Genetic Algorithm represents an appliance schedule as a chromosome.

Each gene represents the starting hour of one appliance.

The algorithm follows these steps:

1. Initialize a population of candidate schedules.
2. Evaluate each candidate using the fitness function.
3. Select parents using Tournament Selection.
4. Generate offspring using One-Point Crossover.
5. Apply Random-Reset Mutation.
6. Preserve the best individuals using Elitism.
7. Repeat until the specified number of generations is reached.
8. Return the best schedule found.

The algorithm supports two population initialization methods:

- **Random Initialization:** Generates random valid starting times.
- **Sobol Initialization:** Uses Sobol low-discrepancy sequences to generate candidate schedules.

The initial population can also include the baseline schedule.

### 3.2 Memetic Algorithm (MA)

The Memetic Algorithm extends the Genetic Algorithm by integrating Local Search.

After generating offspring through crossover and mutation, Local Search attempts to improve selected candidate schedules.

For each selected appliance, the algorithm explores nearby starting times by shifting the operating time forward or backward.

Improving changes are accepted, and the resulting schedule replaces the original chromosome.

This follows the Lamarckian approach, combining:

- Global exploration through Genetic Algorithm operations.
- Local exploitation through Local Search.

The Local Search fraction and iteration limit are configurable.

### 3.3 Fitness Function

The optimization process minimizes a weighted fitness function:

```text
Fitness =
    W_COST × (Cost / Baseline Cost)
  + W_PEAK × (Peak Grid / Baseline Peak Grid)
  + WINDOW_PENALTY × Violations
  + Peak Penalty
```

The fitness function considers:

- **Electricity Cost:** Total cost of imported grid electricity.
- **Peak Grid Demand:** Maximum grid power demand.
- **Constraint Violations:** Penalties for violating appliance operating windows.
- **Peak Penalty:** Additional penalty when grid demand exceeds the configured peak threshold.

Lower fitness values indicate better schedules.

The default objective weights are configured in `data/data.py`.

---

## 4. Energy Scenarios

The system includes five predefined scenarios:

| Scenario | Description |
|---|---|
| No Solar – Unoptimised | Standard household without solar generation, using default appliance schedules. |
| No Solar – Optimised | Standard household without solar generation, optimized using GA and MA. |
| Solar – Summer | Household with 4 kWp solar generation during a summer day. |
| Solar – Winter | Household with approximately 50% of the summer solar generation. |
| Dual EV + Solar | Household with two electric vehicles and solar generation, used as a peak-demand stress test. |

The default household configuration contains nine appliance profiles, while the dual-EV scenario includes an additional EV charger.

Users can also modify appliance configurations and hourly environmental parameters through the GUI.

---

## 5. System Model

### Appliance Scheduling

Each appliance is represented using:

- Appliance name.
- Power consumption (kW).
- Operating duration.
- Interruptible or non-interruptible operating cycle.
- Earliest permitted starting time.
- Latest permitted ending time.
- Default starting time.

Each chromosome contains one starting-time gene per appliance.

Non-interruptible appliances operate continuously for their required duration.

Interruptible appliances use the existing scheduling heuristic to allocate their operating hours.

### Energy Calculation

For each hour:

```text
Total Load = Fixed Household Load + Appliance Load

Grid Import = max(0, Total Load - Solar Generation)
```

Electricity cost is calculated using hourly grid imports and the corresponding electricity prices.

CO₂ emissions are estimated using grid electricity consumption and the configured grid emission factor. Solar generation is assumed to have zero operational emissions in this model.

Excess solar generation is not exported to the grid and receives no export credit.

---

## 6. Technologies and Development Platform

| Component | Technology |
|---|---|
| Programming Language | Python |
| Optimization Algorithms | Genetic Algorithm & Memetic Algorithm |
| Numerical Computation | NumPy, SciPy |
| Data Processing | Pandas |
| Visualization | Matplotlib, Plotly |
| Graphical User Interface | Streamlit |
| Testing | Python unittest |
| Data Storage | CSV |

---

## 7. Graphical User Interface

GridLab provides an interactive graphical interface built with Streamlit.

The application contains four main sections:

### 01 – Configure

Allows users to:

- Select an energy scenario.
- Choose the optimization mode.
- Edit appliance profiles.
- Enable or disable individual appliances.
- Enable all or disable all appliances.
- Add new appliance profiles.
- Delete selected appliance profiles.
- Restore scenario defaults.
- Modify hourly electricity prices, solar generation, and fixed household load.
- Configure optimization parameters.
- Start a new simulation.

### 02 – Live Results

Displays the results of the latest completed simulation, including:

- Daily electricity cost.
- Peak grid demand.
- CO₂ emissions.
- Fitness values.
- Baseline, GA, and MA comparison tables.
- Load and energy visualizations.
- Fitness convergence curves.
- Actual appliance operating schedules.
- Repeated-run statistical summaries.

Users can download comparison tables, schedules, and individual run results as CSV files.

### 03 – Model & Methods

Explains the system's scheduling representation, objective function, energy calculations, and optimization methods.

### 04 – Saved Experiments

Displays previously generated experimental CSV files. These are original saved experiment results and are not recalculated by the current GUI simulation.

---

## 8. Project Structure

```text
smart-grid-ga-ma/
│
├── app.py
├── main.py
├── gui_engine.py
├── tuning.py
├── requirements.txt
├── GUI_README.md
├── GUI_TEST_RESULTS.txt
│
├── data/
│   ├── __init__.py
│   └── data.py
│
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── fitness.py
│   ├── ga.py
│   ├── local_search.py
│   ├── ma.py
│   └── PLOTS.py
│
├── tests/
│   ├── __init__.py
│   ├── test_fitness.py
│   ├── test_gui_engine.py
│   └── test_ma.py
│
├── results/
│   ├── results.csv
│   ├── summary.csv
│   ├── tuning.csv
│   └── extra_metrics.csv
│
├── report/
│   ├── AI_Project_Report_Smart_Grid_GA_MA_v2 1.pdf
│   └── plots/
│       ├── 01_cost_comparison_all_scenarios.png
│       ├── 02_fitness_convergence_all_scenarios.png
│       ├── 03_execution_time_all_scenarios.png
│       ├── 04_system_performance_all_scenarios.png
│       ├── 05_convergence_per_generation.png
│       ├── 06_fitness_vs_evaluations.png
│       └── 07_load_profile_summer.png
│
└── extra/
    ├── analyze.py
    ├── convergence.py
    ├── diagnose_peak.py
    ├── exhaustive_search.py
    ├── peaktest.py
    └── sample_output.py
```

---

## 9. Installation and Setup

### Prerequisites

- Python 3.10 or newer.
- pip package manager.

Python 3.11 or 3.12 is recommended.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Abderlhmanayman/smart-grid-ga-ma
cd smart-grid-ga-ma
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

**Windows:**

```bash
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### Step 3: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

---

## 10. Running the Application

To launch the graphical interface:

```bash
python -m streamlit run app.py
```

Open the local URL displayed in the terminal.

Select the desired scenario and algorithm, configure the appliance profiles and hourly environment, then click **Run simulation**.

Open the Live Results tab to inspect the optimization results.

---

## 11. Running Experiments

The project supports automated experiments across all five predefined scenarios.

### Standard Experiments

```bash
python main.py
```

The standard experiment configuration includes:

- Five predefined scenarios.
- Two optimization algorithms: GA and MA.
- 30 independent runs per algorithm and generation budget.
- Four generation budgets: 10, 20, 50, and 100.
- A fixed baseline reference for each scenario.
- Multiple random seeds.

The generated files are:

```text
results/results.csv
results/summary.csv
```

### Quick Experiments

```bash
python main.py quick
```

Runs a reduced experiment configuration:

- Three independent seeds.
- Generation budgets of 5 and 10.
- All predefined scenarios.
- Both GA and MA.

This configuration is useful for quick testing and debugging.

### Parameter Tuning

To run the dedicated parameter tuning experiment:

```bash
python tuning.py
```

The tuning experiment evaluates:

**Population Sizes:**
- 30
- 50
- 100

**Mutation Probabilities:**
- 0.05
- 0.1
- 0.2

The tuning process compares GA and MA using two selected scenarios:

- Solar Summer.
- Dual EV + Solar.

It uses 10 independent seeds and 10 generations for each configuration.

Results are saved in:

```text
results/tuning.csv
```

---

## 12. Generating Visualizations

The project includes a combined visualization module.

Run:

```bash
python -m src.PLOTS
```

This module reads the existing experiment CSV files, validates the data, and generates four combined figures:

1. Cost comparison across all scenarios.
2. Fitness convergence comparison.
3. Execution time comparison.
4. Overall system performance comparison.

Generated figures are saved in:

```text
report/plots/
```

The visualization script does not rerun optimization experiments or modify the experiment CSV files.

---

## 13. Running Unit Tests

To execute the project's unit tests:

```bash
python -m unittest discover -v
```

The test suite covers:

- Fitness evaluation.
- Appliance constraints.
- Energy calculations.
- GA and MA behavior.
- Local Search functionality.
- GUI engine functionality.
- Scenario handling.
- Scheduling and load consistency.

The current project verification record reports 17 passing unit tests and successful Python compilation.

Browser-based Streamlit widget testing still requires manual verification in a local environment.

---

## 14. Experimental Results and Evaluation Metrics

The project evaluates the optimization algorithms using the following metrics:

| Metric | Description |
|---|---|
| Fitness | Overall optimization objective value. |
| Electricity Cost | Total cost of imported grid electricity. |
| Peak Grid Demand | Maximum power imported from the grid. |
| CO₂ Emissions | Estimated emissions from grid electricity consumption. |
| Execution Time | Time required to execute an optimization algorithm. |
| Fitness Convergence | Improvement in fitness across generations. |
| Evaluations | Number of fitness evaluations performed. |

The experiment results include mean fitness, standard deviation, best fitness, average cost, peak grid demand, CO₂ emissions, and execution time.

The results are used to compare the performance of Baseline, GA, and MA under different household energy conditions.

---

## 15. Project Documentation

The detailed project report is available at:

```text
report/AI_Project_Report_Smart_Grid_GA_MA_v2 1.pdf
```

It covers:

- Problem definition and project objectives.
- Related applications and literature review.
- System design and energy modelling.
- Genetic and Memetic Algorithms.
- Local Search implementation.
- Experimental methodology.
- Performance comparisons.
- Results analysis and future improvements.

Additional GUI usage instructions are available in:

```text
GUI_README.md
```

---

## 16. Important Assumptions and Limitations

- The simulation uses illustrative hourly electricity price units rather than an official electricity tariff.
- The CO₂ emission factor is a configurable project assumption and should be interpreted according to its documented source.
- Solar energy is used locally, with no grid export credit.
- The system models a 24-hour scheduling horizon with one-hour time slots.
- Interruptible appliance cycles use the existing scheduling heuristic.
- The implemented evolutionary operators are Tournament Selection, One-Point Crossover, Random-Reset Mutation, and Elitist Replacement.
- The current GUI provides configuration and comparison features but does not introduce a third optimization algorithm.

---

## 17. Conclusion

GridLab demonstrates the application of evolutionary optimization techniques to household energy scheduling.

By combining Genetic Algorithms with Local Search, the system explores and improves appliance schedules while considering electricity prices, solar energy generation, peak grid demand, and operating constraints.

The comparison between Baseline, GA, and MA provides an experimental evaluation of their performance across different household energy scenarios.

The project illustrates how intelligent scheduling can contribute to more efficient household energy management and improved utilization of renewable energy.
