# Brick ERP v21

## Manufacturing costing

Bhatta conversion now supports manufacturing-grade cost capitalization:

- Kachi Eint input cost is moved through Bhatta WIP.
- Finalized production-circle labour costs (Thapaire, Bharai, Nakasi and Jamadaar commission) can be automatically capitalized.
- Existing posted Jalai/Fuel/Electricity/Miscellaneous expense vouchers can be selected once and capitalized into a Bhatta batch.
- Cost allocations are locked against duplicate use.
- Finished Pakki Eint receives the full absorbed cost, including wastage.
- Actual batch total cost and output unit cost are stored.
- New account 1350: Bhatta Work in Process.
- Inventory average/unit costing precision increased to 4 decimal places.

## Verification

Backend regression suite: **28 passed, 0 failures** using isolated SQLite test database.

Frontend source was checked for the previous Production JSX syntax error. A full Vite build could not be completed because React/Vite dependencies are not installed and npm cache has no offline packages.
