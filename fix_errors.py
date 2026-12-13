import pandas as pd
df = pd.read_csv('manual_corrected_version.csv', dtype = str)
df = df.fillna("")

integer_columns = ["vessel IMO", "discard", "high risk"]
for item in integer_columns:
    df[item] = df[item].astype(str).str.strip()
    df[item] = df[item].str.replace(r"\.0$", "", regex = True)

#Correct the cases where the row is marked as discarded but the corrected name is not empty and the vessel IMO is empty. In this case, we will set the corrected name to empty.
discard_is_1 = df["discard"].astype(str) == "1"
imo_is_empty = df["vessel IMO"] == ""
has_corrected_name = df["corrected_name"] != ""
combined = discard_is_1 & imo_is_empty & has_corrected_name
df.loc[combined, "corrected_name"] = ""

#Correct the cases where the row is marked as discarded but both corrected name and vessel IMO are not empty
has_vessel_imo = df["vessel IMO"] != ""
combined2 = discard_is_1 & has_vessel_imo & has_corrected_name
df.loc[combined2, "corrected_name"] = ""
df.loc[combined2, "vessel IMO"] = ""

#Correct the cases where corrected manual is the same as vessel key
vessel_key_equals_corrected_manual = df["vessel_key"] == df["corrected manual"]
df.loc[vessel_key_equals_corrected_manual, "corrected manual"] = ""

#Correct the cases where vessel IMO is empty (which means the row is marked as discarded) but corrected manual is not empty 
corrected_manual_not_empty_but_imo_empty = (df["corrected manual"] != "") & (df["vessel IMO"] == "")
df.loc[corrected_manual_not_empty_but_imo_empty, "corrected manual"] = ""

#Set discard to 0 for any row with a vessel IMO that is not empty
has_imo = df["vessel IMO"] != ""
df.loc[has_imo, "discard"] = "0"

#Set high risk to 0 for any row where high risk is blank
is_blank_high_risk = df["high risk"] == ""
df.loc[is_blank_high_risk, "high risk"] = "0"

df.to_csv("error_free_dataset.csv", index = False)
