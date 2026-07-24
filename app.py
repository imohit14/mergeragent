import pandas as pd
import streamlit as st

import excel_tools
from agent import run_merge_agent

st.set_page_config(page_title="Intelligent Excel Merge Agent", page_icon="🔗", layout="centered")

st.title("🔗 Intelligent Excel Merge Agent")
st.caption("Built with AutoGen — upload two spreadsheets and let the agent figure out how to merge them")

with st.expander("ℹ️ How this agent works", expanded=False):
    st.markdown(
        "1. You upload two Excel files (optionally with instructions like "
        "_\"keep all employees\"_ or _\"only keep records present in both files\"_)\n"
        "2. The agent calls `get_schema_info` to see both files' columns and sample rows\n"
        "3. It looks for a merge key: exact column-name matches, semantically similar names "
        "(e.g. `Employee ID` vs `Emp_ID`), or — if names don't help — it calls "
        "`check_value_overlap` to see whether the actual *values* line up\n"
        "4. It assigns a **confidence score** and either merges automatically (≥90%), "
        "merges but flags it for confirmation (60-89%), or asks you to pick manually (<60%)\n"
        "5. It calls `merge_files`, reviews the result for unmatched rows / duplicates / "
        "missing values, and writes a Merge Report\n"
        "6. You can always override its choice below and re-merge manually\n"
    )

st.subheader("Upload Files")

col1, col2 = st.columns(2)
with col1:
    file1 = st.file_uploader("Upload First Excel", type=["xlsx", "xls"], key="upload1")
with col2:
    file2 = st.file_uploader("Upload Second Excel", type=["xlsx", "xls"], key="upload2")


def load_sheet(uploaded_file, label: str):
    if uploaded_file is None:
        return None, None
    excel_file = pd.ExcelFile(uploaded_file)
    sheet_name = excel_file.sheet_names[0]
    if len(excel_file.sheet_names) > 1:
        sheet_name = st.selectbox(f"{label}: choose sheet", excel_file.sheet_names, key=f"sheet_{label}")
    return excel_file.parse(sheet_name), uploaded_file.name


df1, name1 = load_sheet(file1, "File 1")
df2, name2 = load_sheet(file2, "File 2")

if df1 is not None:
    st.write(f"**{name1}** — {len(df1)} rows, columns: {list(df1.columns)}")
    st.dataframe(df1.head(), use_container_width=True)
if df2 is not None:
    st.write(f"**{name2}** — {len(df2)} rows, columns: {list(df2.columns)}")
    st.dataframe(df2.head(), use_container_width=True)

instructions = st.text_input(
    "Optional instructions for the agent",
    placeholder="e.g. Keep all employees / Only keep records present in both files",
)

submitted = st.button(
    "🔍 Analyze & Merge Files", use_container_width=True, disabled=(df1 is None or df2 is None)
)

if submitted:
    excel_tools.set_dataframes(df1, df2, name1, name2)
    with st.spinner("Agent is analyzing schemas and planning the merge..."):
        try:
            outcome = run_merge_agent(name1, name2, instructions)
        except Exception as exc:
            st.error(f"Agent run failed: {exc}")
            st.stop()

    st.session_state["agent_outcome"] = outcome
    st.session_state["df1"], st.session_state["df2"] = df1, df2
    st.session_state["name1"], st.session_state["name2"] = name1, name2
    st.session_state.pop("manual_result", None)

outcome = st.session_state.get("agent_outcome")

if outcome:
    st.subheader("🛠️ Tool Calls Made by the Agent")
    for finding in outcome["tool_findings"]:
        st.write(f"**{finding['tool']}**")
        st.code(finding["result"], language="json")

    st.subheader("📄 Merge Report")
    st.markdown(outcome["report"])
    if outcome["decision"]:
        st.json(outcome["decision"])

if "df1" in st.session_state:
    st.subheader("🔧 Manually Choose Merge Key / Join Type")
    d_df1, d_df2 = st.session_state["df1"], st.session_state["df2"]

    c1, c2, c3 = st.columns(3)
    with c1:
        manual_key1 = st.selectbox("File 1 column", list(d_df1.columns), key="manual_key1")
    with c2:
        manual_key2 = st.selectbox("File 2 column", list(d_df2.columns), key="manual_key2")
    with c3:
        manual_how = st.selectbox("Join type", ["left", "inner", "right", "outer"], key="manual_how")

    if st.button("Merge with these settings"):
        excel_tools.set_dataframes(d_df1, d_df2, st.session_state["name1"], st.session_state["name2"])
        st.session_state["manual_result"] = excel_tools.merge_files(manual_key1, manual_key2, manual_how)

    manual_result = st.session_state.get("manual_result")
    if manual_result:
        st.write("**Merge summary**")
        st.json(manual_result)

merged_df = excel_tools.get_merged_dataframe()
if merged_df is not None:
    st.subheader("✅ Merged Result")
    st.dataframe(merged_df.head(20), use_container_width=True)
    st.download_button(
        "⬇️ Download Merged File",
        data=excel_tools.get_merged_excel_bytes(),
        file_name="merged_output.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
