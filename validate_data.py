import random
import pandas as pd 
import re
from tqdm import tqdm
from ddgs import DDGS
import time
from thefuzz import fuzz

df = pd.read_csv('error_free_autofilled_dataset.csv', dtype = str)

df.columns = df.columns.str.strip()

audit_log = []

def is_valid_imo(value):
    s = str(value).strip().replace(" ", "").split(".")[0]

    if len(s) != 7 or not s.isdigit():
        return False

    weights = [7, 6, 5, 4, 3, 2]
    digits = []

    for char in s:
        digits.append(int(char))

    weighted_sum = 0

    for i in range(6):
        weighted_sum += digits[i] * weights[i]

    calculated_last_digit = weighted_sum % 10
    actual_last_digit = digits[6]

    return calculated_last_digit == actual_last_digit

with DDGS() as ddgs:
    for index, row in tqdm(df.iterrows(), total = len(df), desc = 'Scraping IMOs'):
        
        vessel_key = str(row.get('vessel_key', '')).strip()
        manual_imo = str(row.get('vessel IMO', '')).strip()
        corrected_name = str(row.get('corrected name', '')).strip()

        is_manual_imo_blank = manual_imo.lower() in ['', 'nan', 'none', 'null']
        
        search_line = f'{vessel_key} vessel imo'
        
        try:
            raw_results = list(ddgs.text(search_line, max_results = 10))
            time.sleep(random.uniform(3, 6))
        except Exception as e:
            error_message = str(e).lower()
            if "no results found" in error_message:
                raw_results = []
            else:
                print(f'Search failed for {vessel_key}: {e}')
                row['high risk'] = '1'
                row['Notes'] = 'Search blocked/failed due to network'
                audit_log.append(row)
                time.sleep(random.uniform(10, 20))
                continue
        
        if not raw_results:
            if not is_manual_imo_blank:
                row['high risk'] = '1'
                row['Notes'] = 'No raw search results found, but manual IMO is not blank'
                audit_log.append(row)
                continue
        
        imo_scores = {}
        invalid_vessel_detected = False
        invalid_keywords = ['yacht','tanker','bulk carrier','passenger','cruise','ferry','tug','barge','fishing','naval','ore carrier']
        valid_results_count = 0

        for r in raw_results:
            snippet = r.get('body', '') + ' ' + r.get('title', '')
            snippet_lower = snippet.lower()
            
            if any(keyword in snippet_lower for keyword in invalid_keywords):
                invalid_vessel_detected = True
                continue

            valid_results_count += 1
            for match in re.finditer(r'\b\d{7}\b', snippet):
                imo = match.group()

                if not is_valid_imo(imo):
                    continue

                imo_start_position = match.start()
                #Slice a window of 60 characters before and after the IMO
                start_index = max(0, imo_start_position - 60)
                end_index = min(len(snippet_lower), imo_start_position + len(imo) + 60)
                local_window = snippet_lower[start_index:end_index]
                score = fuzz.partial_ratio(vessel_key.lower(), local_window)

                if imo not in imo_scores or score > imo_scores[imo]:
                    imo_scores[imo] = score

            if valid_results_count == 5:
                break
        
        found_imos_list = list(imo_scores.keys())
        needs_audit = False
        notes = []
        
        if invalid_vessel_detected and valid_results_count == 0:
            row['discard'] = '1'
            needs_audit = True
            notes.append('Only invalid vessel types are found in the search results')
        
        if len(found_imos_list) == 0:
            if not is_manual_imo_blank:
                needs_audit = True
                notes.append('No IMO got extracted from valid snippets, but manual entry is not blank')
        else:
            top_imo = None
            top_score = -1
            runner_up_score = -1

            for imo, score in imo_scores.items():
                if score > top_score:
                    runner_up_score = top_score
                    top_score = score
                    top_imo = imo
                elif score > runner_up_score:
                    runner_up_score = score

            if top_score < 60:
                if not is_manual_imo_blank and row.get('high risk', '0') != "1":
                    needs_audit = True
                    notes.append(f'The top match score is low but there is a manual entry that is not marked as high risk')
            else:
                if len(found_imos_list) == 1:
                    extracted_imo = found_imos_list[0]
                    if not is_manual_imo_blank and extracted_imo != manual_imo:
                        needs_audit = True
                        notes.append('The single scraped IMO does not match the manual entry')
                    elif is_manual_imo_blank:
                        needs_audit = True
                        notes.append('The scraped IMO is found but the manual entry is blank')
                else:
                    if (top_score - runner_up_score) >= 15:
                        if is_manual_imo_blank:
                            needs_audit = True
                            notes.append(f'There is a clear top match ({top_imo}), but manual entry is blank')
                        elif top_imo != manual_imo:
                            needs_audit = True
                            notes.append(f'There is a clear top match, but the top match ({top_imo}) differs from manual entry')
                    else:
                        row['high risk'] = '1'
                        needs_audit = True
                        if is_manual_imo_blank:
                            notes.append('Multiple possible matches, but manual entry is blank')
                        else: #Doesn't matter if the manual entry matches or not, because there are multiple possible matches
                            notes.append('More than one possible matches, this row requires manually checking')
        
        if needs_audit: 
            row['scraped_imos'] = ', '.join(found_imos_list)
            if imo_scores:
                row['match_score'] = max(imo_scores.values())
            else:
                row['match_score'] = 0
            row['Notes'] = '; '.join(notes)
            audit_log.append(row)

if audit_log != []:
    audit_df = pd.DataFrame(audit_log)
    audit_df.to_csv('audit_discrepancies.csv', index = False)
    print(f'Audit complete. Found {len(audit_df)} discrepancies.')
else:
    print('No discrepancies found.')
