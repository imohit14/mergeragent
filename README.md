# Intelligent Excel Merge Agent

A Streamlit app that uses an [AutoGen](https://microsoft.github.io/autogen/) agent (backed by Azure OpenAI) to merge two Excel files without you having to tell it which column to join on.

## How it works

1. Upload two Excel files, optionally with instructions (e.g. *"keep all employees"* or *"only keep records present in both files"*).
2. The agent calls `get_schema_info` to see both files' columns and sample rows.
3. It looks for a merge key: exact column-name matches, semantically similar names (e.g. `Employee ID` vs `Emp_ID`), or — if names don't help — it calls `check_value_overlap` to see whether the actual values line up.
4. It assigns a confidence score and either merges automatically (≥90%), merges but flags it for confirmation (60-89%), or asks you to pick manually (<60%).
5. It calls `merge_files`, reviews the result for unmatched rows / duplicates / missing values, and writes a Merge Report.
6. You can always override its choice and re-merge manually with a chosen key and join type.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit UI — file upload, triggers the agent, shows results, manual merge fallback |
| `agent.py` | Builds and runs the AutoGen `AssistantAgent` against Azure OpenAI |
| `excel_tools.py` | Tool functions the agent calls: `get_schema_info`, `check_value_overlap`, `merge_files` |
| `prompts.py` | System prompt describing the agent's merge-key selection and reporting process |
| `config.py` | Loads Azure OpenAI settings from `.env` |
| `_make_sample_data.py` | Generates the sample `.xlsx` files under `sample_data/` |

## Setup

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create a `.env` file in the project root with your Azure OpenAI credentials:

   ```
   AZURE_OPENAI_API_KEY=your-api-key
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_OPENAI_DEPLOYMENT=your-deployment-name
   AZURE_OPENAI_MODEL=your-model-name
   AZURE_OPENAI_API_VERSION=2024-xx-xx
   ```

3. Run the app:

   ```bash
   streamlit run app.py
   ```

4. Open [http://localhost:8501](http://localhost:8501) in your browser.

## Sample data

`sample_data/` contains a few `.xlsx` files (employee master, salary, payroll, staff directory) you can use to try out the agent without preparing your own spreadsheets.
