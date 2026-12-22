from pathlib import Path
import importlib.util
import tempfile

import pandas as pd
import streamlit as st


BARCODE_REPORT_PATH = Path(__file__).with_name("barcode_report (1).py")


@st.cache_resource
def load_barcode_report_module():
    spec = importlib.util.spec_from_file_location(
        "barcode_report_module",
        BARCODE_REPORT_PATH,
    )
    if spec is None or spec.loader is None:
        raise ImportError(f"Unable to load {BARCODE_REPORT_PATH}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def render_tip_viewer():
    st.title("Known Tip Reader")

    uploaded_file = st.file_uploader(
        "Upload an Excel file",
        type=["xlsx", "xls"],
        key="tip_file",
    )

    if uploaded_file is None:
        return

    try:
        excel_file = pd.ExcelFile(uploaded_file)
        sheet_names = excel_file.sheet_names
        selected_sheet = st.selectbox("Select a sheet", sheet_names)
        df = pd.read_excel(uploaded_file, sheet_name=selected_sheet)

        if df.shape[1] >= 5:
            df.iloc[:, 4] = df.iloc[:, 4].apply(
                lambda value: str(value).strip()
                if pd.notna(value)
                else value
            )

        column_config = None
        if df.shape[1] >= 5:
            column_config = {
                df.columns[4]: st.column_config.LinkColumn(
                    "LEAP Link",
                    help="Open this web link",
                )
            }

        keyword = st.text_input("Search entire sheet")

        if keyword.strip():
            keyword_lower = keyword.strip().lower()
            cells_match = df.fillna("").astype(str).apply(
                lambda column: column.str.lower().str.contains(
                    keyword_lower,
                    regex=False,
                )
            )
            filtered_df = df.loc[cells_match.any(axis=1)]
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
            st.write(f"**Rows:** {df.shape[0]} | **Columns:** {df.shape[1]}")
            st.dataframe(
                df,
                use_container_width=True,
                column_config=column_config,
            )

    except Exception as exc:
        st.error(f"Error reading file: {exc}")


def render_pivot_report():
    st.title("Barcode Pivot Report")

    if not BARCODE_REPORT_PATH.exists():
        st.error(f"Report module not found: {BARCODE_REPORT_PATH}")
        return

    report_module = load_barcode_report_module()
    source_mode = st.radio(
        "Report source",
        ["Upload a file", "Download from URL"],
        horizontal=True,
    )

    source_path = None
    if source_mode == "Upload a file":
        uploaded_report = st.file_uploader(
            "Upload report",
            type=["xlsx", "xls", "xlsm", "csv"],
            key="report_file",
        )
        if uploaded_report is not None:
            suffix = Path(uploaded_report.name).suffix
            temporary_dir = Path(tempfile.gettempdir())
            source_path = temporary_dir / uploaded_report.name
            source_path.write_bytes(uploaded_report.getvalue())
    else:
        source_url = st.text_input("Report URL")
        if st.button("Download report"):
            if not source_url.strip():
                st.warning("Enter a report URL.")
            else:
                try:
                    download_dir = Path(tempfile.gettempdir()) / "barcode_reports"
                    source_path = report_module.download_excel_report(
                        source_url.strip(),
                        download_dir,
                    )
                    st.session_state["barcode_source_path"] = str(source_path)
                    st.success(f"Downloaded: {source_path.name}")
                except Exception as exc:
                    st.error(f"Unable to download report: {exc}")

        saved_source = st.session_state.get("barcode_source_path")
        if saved_source:
            source_path = Path(saved_source)

    if source_path is None:
        return

    try:
        source_df = report_module.load_excel_data(source_path)
    except Exception as exc:
        st.error(f"Unable to read report: {exc}")
        return

    st.caption(f"Source: {source_path.name}")
    st.write(f"**Rows:** {source_df.shape[0]} | **Columns:** {source_df.shape[1]}")

    columns = list(source_df.columns)
    default_index = "Ticket Status" if "Ticket Status" in columns else columns[0]
    default_columns = "Time Frame" if "Time Frame" in columns else columns[-1]
    numeric_columns = [
        column
        for column in columns
        if pd.api.types.is_numeric_dtype(source_df[column])
    ]
    default_values = "Ticket Number" if "Ticket Number" in columns else (
        numeric_columns[0] if numeric_columns else columns[-1]
    )

    index_column = st.selectbox(
        "Row index",
        columns,
        index=columns.index(default_index),
    )
    pivot_column = st.selectbox(
        "Pivot columns",
        columns,
        index=columns.index(default_columns),
    )
    value_column = st.selectbox(
        "Value column",
        columns,
        index=columns.index(default_values),
    )
    aggfunc = st.selectbox(
        "Aggregation",
        ["sum", "count", "mean", "min", "max"],
    )
    sheet_name = st.text_input("Pivot sheet name", "Pivot")

    actioned_by_filter = None
    if "Actioned By" in source_df.columns:
        actioned_by_values = sorted(
            {
                str(value).strip()
                for value in source_df["Actioned By"].dropna()
                if str(value).strip()
            }
        )
        selected_actioned_by = st.multiselect(
            "Filter Actioned By",
            actioned_by_values,
            default=[
                value
                for value in ["nr3", "mhussain3"]
                if value in actioned_by_values
            ],
        )
        actioned_by_filter = selected_actioned_by or None

    if st.button("Build pivot report"):
        try:
            output_dir = Path(tempfile.gettempdir()) / "barcode_reports"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_path = output_dir / "pivot_report.xlsx"
            report_module.build_pivot_table_sheet(
                source_path=source_path,
                output_path=output_path,
                index=index_column,
                columns=pivot_column,
                values=value_column,
                aggfunc=aggfunc,
                sheet_name=sheet_name,
                actioned_by_filter=actioned_by_filter,
            )
            st.success(f"Created: {output_path.name}")
            st.download_button(
                "Download pivot report",
                data=output_path.read_bytes(),
                file_name=output_path.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        except Exception as exc:
            st.error(f"Unable to build pivot report: {exc}")


st.set_page_config(
    page_title="Excel Tools",
    layout="wide",
)

tip_tab, report_tab = st.tabs(["Known Tips Viewer", "Barcode Pivot Report"])

with tip_tab:
    render_tip_viewer()

with report_tab:
    render_pivot_report()
