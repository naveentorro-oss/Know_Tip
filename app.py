from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

st.title("Known Tip Reader")

DEFAULT_EXCEL_PATH = Path(__file__).with_name("known_tips.xlsx")

uploaded_file = st.file_uploader(
    "Upload an Excel file",
    type=["xlsx", "xls"],
    key="known_tip_excel",
)

if uploaded_file is not None:
    st.session_state["known_tip_excel_bytes"] = uploaded_file.getvalue()
    st.session_state["known_tip_excel_name"] = uploaded_file.name

if uploaded_file is not None:
    excel_source = uploaded_file
elif "known_tip_excel_bytes" in st.session_state:
    excel_source = BytesIO(st.session_state["known_tip_excel_bytes"])
    st.caption(f"Using uploaded file: {st.session_state['known_tip_excel_name']}")
elif DEFAULT_EXCEL_PATH.exists():
    excel_source = DEFAULT_EXCEL_PATH
    st.caption(f"Using bundled file: {DEFAULT_EXCEL_PATH.name}")
else:
    excel_source = None
    st.info("Upload an Excel file or add known_tips.xlsx beside app.py.")

if excel_source is not None:
    try:
        # Load the Excel file to inspect sheet names
        if hasattr(excel_source, "seek"):
            excel_source.seek(0)
        excel_file = pd.ExcelFile(excel_source)
        sheet_names = excel_file.sheet_names

        # Dropdown to select a sheet if there are multiple
        selected_sheet = st.selectbox("Select a sheet", sheet_names)

        # Read the selected sheet into a DataFrame
        if hasattr(excel_source, "seek"):
            excel_source.seek(0)
        df = pd.read_excel(excel_source, sheet_name=selected_sheet)
        if df.shape[1] >= 5:
            df.iloc[:, 4] = df.iloc[:, 4].apply(
                lambda value: str(value).strip()
                if pd.notna(value) else value
            )

        column_config = {
            df.columns[4]: st.column_config.LinkColumn(
                "LEAP Link",
                help="Open this web link",
            )
        } if df.shape[1] >= 5 else None

        # Search for a keyword across every value and column name in the sheet
        keyword = st.text_input("Search entire sheet")

        if keyword.strip():
            keyword_lower = keyword.strip().lower()
            cells_match = df.fillna("").astype(str).apply(
                lambda column: column.str.lower().str.contains(
                    keyword_lower, regex=False
                )
            )

            matching_rows = cells_match.any(axis=1)
            filtered_df = df.loc[matching_rows]

            st.write(
                f"**Rows:** {df.shape[0]} | **Columns:** {df.shape[1]} "
                f"| **Matches:** {len(filtered_df)}"
            )
            st.dataframe(
                filtered_df,
                use_container_width=True,
                column_config=column_config,
            )
        else:
            # Display basic info and the interactive table
            st.write(f"**Rows:** {df.shape[0]} | **Columns:** {df.shape[1]}")
            st.dataframe(
                df,
                use_container_width=True,
                column_config=column_config,
            )

    except Exception as e:
        st.error(f"Error reading file: {e}")
