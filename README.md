I wrote the python files in this repository for a professor's research project on marine vessels.
The original dataset contained messy vessel names copied directly from web scraping. I cleaned it first, then manually researched each vessel and recorded their International Maritime Organization (IMO) number. Lastly, I wrote some programs to check and correct my work.

clean_data.py: Removes any unwanted rows before manually collecting data

identify_logical_errors.ipynb: After manual collection this identifies any inconsistency and invalid IMOs

fix_errors.py: Fix the inconsistencies

validate_data.py: search for IMOs using web scrapper, compares the result with my manual entries, and flags any differences or uncertain cases
Flagged entries are saved in audit_discrepancies.csv for me to manually check.

Tools used: Python, pandas library, Jupyter Notebook, DDGS, TheFuzz, and tqdm
