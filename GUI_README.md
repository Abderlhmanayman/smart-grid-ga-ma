# GridLab – Project 20
Python 3.10+ recommended (3.11 or 3.12). From the extracted project directory:

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m streamlit run app.py
```
Open the local URL printed by Streamlit. Configure devices and hourly profiles, choose GA, MA, both or baseline, and press Run simulation. Open Live results. For a quick demo use population 30, 20 generations, one run; for experiments use 10–30 paired seeds. The first run supplies schedules and evolution plots; aggregate statistics cover all runs. Existing CSVs are separately labelled. Costs use illustrative price units, not EGP. The original baseline uses the same interruptible dispatch heuristic as the optimized schedules. Original algorithms and report are retained.

## Verification and limitations
17 unit tests passed, including all five scenarios, actual operating masks vs fitness load, constraints, independent modes and zero-grid cases. Python compilation passed. Streamlit is not installed in the verification environment and installation was unavailable; browser rendering and Streamlit widget integration have not been tested. After installation, manually test all four modes, edit a device and hourly price, submit invalid input, inspect charts and download CSVs. The original operators are tournament selection, one-point crossover, random-reset mutation and elitist replacement; alternative operator families are not implemented by this GUI. The rubric's discussion of operator alternatives, literature review, report, and signed cover sheet remain team deliverables. The existing CO2 factor needs a documented source. No third optimization algorithm is introduced by the GUI.

## Enabled appliance controls (v2)
- The fixed-row editor removes the old row-selection checkboxes. Enabled is the only inclusion toggle. All original profiles begin enabled; use Enable all / Disable all, or edit individual checkboxes.
- Add appliance creates an enabled, editable profile; select names in Appliances to permanently remove and click Delete selected to delete them. Disabled profiles remain editable and can be re-enabled. Maximum 20 profiles per scenario.
- Run simulation applies the current selection to the baseline and all requested algorithms. Disabled devices, including the separately modelled refrigerator, contribute no appliance load. The fixed household load, solar and tariffs remain unchanged. Results show the last run snapshot, not pending edits.
- With no enabled devices, or only devices with fixed start times, the adapter evaluates baseline and skips evolutionary algorithms. With one flexible device, crossover is set to zero because the original one-point operator requires at least two genes. No original algorithm is modified.
- Browser acceptance checklist: toggle a device and run; verify it disappears from the schedule. Disable all and run; verify no GA/MA curves and fixed-load-only demand. Enable one flexible device and run both algorithms. Add a device, edit it, delete it, switch scenarios and return; verify selections and edits are retained. These widget checks require a local Streamlit installation and were not executed here.
