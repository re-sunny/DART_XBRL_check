import pandas as pd
from typing import Dict, Any, List

def diff_financial_data(factsA: List[Dict[str, Any]], factsB: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Compares two versions of parsed XBRL facts lists (Draft/File A vs Final/File B).
    Finds added accounts, deleted accounts, and changed values.
    """
    if not factsA:
        factsA = []
    if not factsB:
        factsB = []

    dfA = pd.DataFrame(factsA)
    dfB = pd.DataFrame(factsB)

    # Resolve empty cases
    if dfA.empty:
        return {
            "added_accounts": [{"tag": c, "name_ko": "N/A", "source": "File B"} for c in set(dfB['tag'] or [])],
            "deleted_accounts": [],
            "modified_values": []
        }
    if dfB.empty:
        return {
            "added_accounts": [],
            "deleted_accounts": [{"tag": c, "name_ko": "N/A", "source": "File A"} for c in set(dfA['tag'] or [])],
            "modified_values": []
        }

    # Extract accounts metadata lists
    tagsA = set(dfA['tag'])
    tagsB = set(dfB['tag'])

    added_tags = tagsB - tagsA
    deleted_tags = tagsA - tagsB
    common_tags = tagsA & tagsB

    # Name mappings helper
    name_ko_map_A = dfA.groupby('tag')['name_ko'].first().to_dict()
    name_ko_map_B = dfB.groupby('tag')['name_ko'].first().to_dict()

    added_accounts = []
    for tag in sorted(added_tags):
        added_accounts.append({
            "tag": tag,
            "name_ko": name_ko_map_B.get(tag, tag),
            "source": "New Version (B)"
        })

    deleted_accounts = []
    for tag in sorted(deleted_tags):
        deleted_accounts.append({
            "tag": tag,
            "name_ko": name_ko_map_A.get(tag, tag),
            "source": "Old Version (A)"
        })

    # Compare values for common concepts and identical contexts
    # Join on tag and context_ref keys
    merged = pd.merge(
        dfA[['tag', 'name_ko', 'context_ref', 'value']],
        dfB[['tag', 'name_ko', 'context_ref', 'value']],
        on=['tag', 'context_ref'],
        suffixes=('_old', '_new')
    )

    # Filter changes
    def normalize_num(v):
        if v is None or pd.isna(v):
            return 0.0
        try:
            return float(v)
        except ValueError:
            return 0.0

    merged['val_old_num'] = merged['value_old'].apply(normalize_num)
    merged['val_new_num'] = merged['value_new'].apply(normalize_num)
    
    # Tolerance for floating points
    diff_mask = (merged['val_old_num'] != merged['val_new_num']) | (merged['value_old'].isna() != merged['value_new'].isna())
    value_changes = merged[diff_mask]

    modified_values = []
    for _, row in value_changes.iterrows():
        old_val = row['value_old']
        new_val = row['value_new']
        num_o = row['val_old_num']
        num_n = row['val_new_num']
        diff = num_n - num_o
        
        # Calculate percentage
        pct = 0.0
        if num_o != 0.0:
            pct = round((diff / num_o) * 100, 2)

        ctx_readable = row['context_ref']
        
        modified_values.append({
            "tag": row['tag'],
            "name_ko": row['name_ko_new'] or row['name_ko_old'] or row['tag'],
            "context_id": ctx_readable,
            "value_old": old_val if old_val is not None and not pd.isna(old_val) else "-",
            "value_new": new_val if new_val is not None and not pd.isna(new_val) else "-",
            "difference": diff,
            "pct_change": pct
        })

    return {
        "added_accounts": added_accounts,
        "deleted_accounts": deleted_accounts,
        "modified_values": modified_values
    }
