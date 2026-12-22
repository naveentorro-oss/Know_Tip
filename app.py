import pandas as pd
import streamlit as st

st.title("Known Tip Reader")

# File uploader widget
uploaded_file = st.file_uploader("Upload an Excel file", type=["xlsx", "xls"])

if uploaded_file is not None:
    try:
        # Load the Excel file to inspect sheet names
        excel_file = pd.ExcelFile(uploaded_file)
        sheet_names = excel_file.sheet_names

        # Dropdown to select a sheet if there are multiple
        selected_sheet = st.selectbox("Select a sheet", sheet_names)

        # Read the selected sheet into a DataFrame
        df = pd.read_excel(uploaded_file, sheet_name=selected_sheet)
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
