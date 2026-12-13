import pandas as pd

df = pd.read_csv('unmatched_for_ra.csv')

df = df.dropna(subset = ['vessel_key'])

#Vessel name missing
df['vessel_key'] = df['vessel_key'].astype(str).str.strip()

#Only have 1-5 digits
cond_numbers = df['vessel_key'].str.match(r'^\d{1,5}$')

#Names containing any direction letters
cond_voyage = df['vessel_key'].str.match(r'^\d+[NSEWnsew]$')

#Entries containing the word "tbn"
cond_tbn = df['vessel_key'].str.contains(r'\bTBN\b', case = False, na = False)

garbage = cond_numbers | cond_voyage | cond_tbn

cleaned_df = df[~garbage]

cleaned_df.to_csv('cleaned_unmatched_vessels_v2.csv', index = False)
