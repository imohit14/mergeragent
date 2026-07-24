import io

import pandas as pd

# Holds the two uploaded dataframes (and the merge result) for the duration of one
# "Analyze & Merge" run. The agent's tools operate on this shared state rather than
# having entire dataframes passed through the LLM.
_state: dict = {"df1": None, "df2": None, "name1": "", "name2": "", "merged": None}


def set_dataframes(df1: pd.DataFrame, df2: pd.DataFrame, name1: str, name2: str) -> None:
    _state["df1"] = df1
    _state["df2"] = df2
    _state["name1"] = name1
    _state["name2"] = name2
    _state["merged"] = None


def get_schema_info() -> dict:
    """Return column names, row counts, and a few sample rows for both uploaded files.
    Always call this first to understand the structure of the two files."""
    df1, df2 = _state["df1"], _state["df2"]
    return {
        "file1": {
            "name": _state["name1"],
            "columns": list(df1.columns.astype(str)),
            "row_count": len(df1),
            "sample_rows": df1.head(3).to_dict(orient="records"),
        },
        "file2": {
            "name": _state["name2"],
            "columns": list(df2.columns.astype(str)),
            "row_count": len(df2),
            "sample_rows": df2.head(3).to_dict(orient="records"),
        },
    }


def check_value_overlap(column1: str, column2: str) -> dict:
    """Check how much the actual VALUES of column1 (in file1) and column2 (in file2) overlap.

    Use this when column names don't match but you suspect the columns represent the
    same entity (e.g. file1 has 'User' and file2 has 'Employee', both containing names)."""
    df1, df2 = _state["df1"], _state["df2"]
    if column1 not in df1.columns:
        return {"error": f"'{column1}' is not a column in file1"}
    if column2 not in df2.columns:
        return {"error": f"'{column2}' is not a column in file2"}

    set1 = set(df1[column1].astype(str).str.strip().str.lower())
    set2 = set(df2[column2].astype(str).str.strip().str.lower())
    overlap = set1 & set2

    return {
        "column1": column1,
        "column2": column2,
        "unique_values_file1": len(set1),
        "unique_values_file2": len(set2),
        "overlap_count": len(overlap),
        "overlap_ratio_file1": round(len(overlap) / len(set1), 2) if set1 else 0.0,
        "overlap_ratio_file2": round(len(overlap) / len(set2), 2) if set2 else 0.0,
    }


def merge_files(left_on: str, right_on: str, how: str) -> dict:
    """Merge file1 and file2 on the given key columns using the given join type
    ('left', 'right', 'inner', or 'outer'). Stores the merged result so it can be
    downloaded, and returns a summary of the merge for data-quality review."""
    df1, df2 = _state["df1"], _state["df2"]

    if left_on not in df1.columns:
        return {"error": f"'{left_on}' is not a column in file1"}
    if right_on not in df2.columns:
        return {"error": f"'{right_on}' is not a column in file2"}
    if how not in ("left", "right", "inner", "outer"):
        return {"error": f"'{how}' is not a valid join type (use left/right/inner/outer)"}

    duplicate_keys_file1 = int(df1[left_on].duplicated().sum())
    duplicate_keys_file2 = int(df2[right_on].duplicated().sum())

    if left_on == right_on:
        merged = pd.merge(df1, df2, on=left_on, how=how, indicator=True)
    else:
        merged = pd.merge(df1, df2, left_on=left_on, right_on=right_on, how=how, indicator=True)

    matched = int((merged["_merge"] == "both").sum())
    only_left = int((merged["_merge"] == "left_only").sum())
    only_right = int((merged["_merge"] == "right_only").sum())
    merged = merged.drop(columns=["_merge"])

    if left_on != right_on and right_on in merged.columns:
        merged = merged.drop(columns=[right_on])

    duplicate_rows = int(merged.duplicated().sum())
    missing_counts = merged.isna().sum()
    missing_values_by_column = {col: int(count) for col, count in missing_counts.items() if count > 0}

    _state["merged"] = merged

    return {
        "rows_file1": len(df1),
        "rows_file2": len(df2),
        "duplicate_keys_file1": duplicate_keys_file1,
        "duplicate_keys_file2": duplicate_keys_file2,
        "rows_output": len(merged),
        "rows_matched": matched,
        "rows_only_in_file1": only_left,
        "rows_only_in_file2": only_right,
        "duplicate_rows_in_output": duplicate_rows,
        "missing_values_by_column": missing_values_by_column,
        "output_columns": list(merged.columns.astype(str)),
    }


def get_merged_dataframe() -> pd.DataFrame | None:
    return _state["merged"]


def get_merged_excel_bytes() -> bytes:
    merged = _state["merged"]
    buffer = io.BytesIO()
    merged.to_excel(buffer, index=False, engine="openpyxl")
    return buffer.getvalue()
