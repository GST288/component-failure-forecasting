import pandas as pd
import numpy as np
import os
import sys

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.abspath(__file__)
        )
    )
)

from db.database import engine


def create_dataset():

    #DIM_FILE = "dim_turbines_india.xlsx"
    #CIM_FILE = "CIM.xlsx"
    #SAP_FILE = "SAP_material.xlsx"
    
    #DIM_FILE = dim_file
    #CIM_FILE = cim_file
    #SAP_FILE = sap_file
    ANALYSIS_DATE = pd.Timestamp.today().normalize()
    # ==========================================================
    # LOAD FILES
    # ==========================================================

    #dim_df = pd.read_excel(DIM_FILE)
    #cim_df = pd.read_excel(CIM_FILE)
    #sap_df = pd.read_excel(SAP_FILE)

    dim_df = pd.read_sql(
        """
        select *
        from cff.dim_turbines
        """,
        engine
    )

    cim_df = pd.read_sql(
        """
        select *
        from cff.cim_events
        """,
        engine
    )

    sap_df = pd.read_sql(
        """
        select *
        from cff.sap_material
        """,
        engine
    )

    dim_df.columns = dim_df.columns.str.strip()
    cim_df.columns = cim_df.columns.str.strip()
    sap_df.columns = sap_df.columns.str.strip()

    dim_df["UnitId"] = (
        dim_df["UnitId"]
        .astype(str)
        .str.strip()
    )

    cim_df["UnitId"] = (
        cim_df["UnitId"]
        .astype(str)
        .str.strip()
    )

    sap_df["UnitID"] = (
        sap_df["UnitID"]
        .astype(str)
        .str.strip()
    )

    # ==========================================================
    # COMMISSIONING DATE
    # ==========================================================

    dim_df["CommissioningDate"] = pd.to_datetime(
        dim_df["CommissioningDate"],
        errors="coerce"
    )

    
    master_df = dim_df[
    [
        "UnitId",
        "ParkName",
        "CommissioningDate",
        "SBU",
        "Country",
        "MainPlatform",
        "ShortUnitType",
        "MKVersion"
    ]
    ].copy()

    # Remove turbines without commissioning date

    master_df = master_df[
        master_df["CommissioningDate"].notna()
    ].copy()

    print(
        "\nMaster Population:",
        master_df["UnitId"].nunique()
    )

# ==========================================================
# CIM
# ==========================================================

    cim_df = cim_df[
        cim_df["EngineeringSystem"]
        .astype(str)
        .str.upper()
        .eq("PTR_GBX")
    ].copy()

    cim_df["FirstMWh"] = pd.to_datetime(
        cim_df["FirstMWh"],
        errors="coerce"
    )

    cim_df["RemovedDate"] = pd.to_datetime(
        cim_df["RemovedDate"],
        errors="coerce"
    )

    # ==========================================================
    # SAP
    # ==========================================================

    sap_df["ActualStart"] = pd.to_datetime(
        sap_df["ActualStart"],
        errors="coerce"
    )

    # Keep latest ActualStart per turbine

    sap_df = (
        sap_df
        .groupby("UnitID", as_index=False)
        .agg(
            ActualStart=("ActualStart", "max")
        )
    )
    sap_df["UnitID"].duplicated().sum()
    # ==========================================================
    # PROCESS EACH SERVICE EVENT CODE
    # ==========================================================

    all_results = []
    summary_rows = []

    service_codes = sorted(
        cim_df["ServiceEventCode"]
        .dropna()
        .unique()
    )
    print("SERVICE CODES FOUND:")
    print(service_codes)

    for sec in service_codes:

        print("\n" + "=" * 80)
        print(f"SERVICE EVENT : {sec}")
        print("=" * 80)

        cim_sec = cim_df[
            cim_df["ServiceEventCode"] == sec
        ]
    # ------------------------------------------------------
    # TURBINE LEVEL AGGREGATION
    # ------------------------------------------------------

        turbine_df = (
            cim_sec
            .groupby("UnitId", as_index=False)
            .agg(
                FirstMWh=("FirstMWh", "min"),
                RemovedDate=("RemovedDate", "max"),
                Failure_Count=(
                    "Event",
                    lambda x: (x == 1).sum()
                ),
                Censor_Count=(
                    "Event",
                    lambda x: (x == 0).sum()
                )
            )
        )

    
    # ------------------------------------------------------
    # MERGE MASTER POPULATION
    # ------------------------------------------------------

        dataset = master_df.merge(
            turbine_df,
            on="UnitId",
            how="left"
        )
        print("\nAFTER MERGE")

        print(
            dataset[
                [
                    "UnitId",
                    "ParkName",
                    "SBU",
                    "Country"
                ]
            ].head(10)
        )
        # Get earliest FirstMWh per turbine from CIM
        firstmwh_lookup = (
            cim_df
            .groupby("UnitId", as_index=False)
            .agg(
                FirstMWh_CIM=("FirstMWh", "min")
            )
        )
        
        dataset = dataset.merge(
            firstmwh_lookup,
            on="UnitId",
            how="left"
        )

        dataset["FirstMWh"] = (
            dataset["FirstMWh"]
            .fillna(dataset["FirstMWh_CIM"])
        )

        dataset.drop(
            columns=["FirstMWh_CIM"],
            inplace=True
        )

        dataset["Country"] = dataset["Country"]
        dataset["SBU"] = dataset["SBU"]
        dataset["ParkName"] = dataset["ParkName"]
        dataset["EngineeringSystem"] = (
            cim_sec["EngineeringSystem"]
            .iloc[0]
        )

        dataset["ServiceEventCode"] = sec

        # ------------------------------------------------------
        # FILL MISSING TURBINES
        # ------------------------------------------------------

        dataset["Failure_Count"] = (
            dataset["Failure_Count"]
            .fillna(0)
            .astype(int)
        )

        dataset["Censor_Count"] = (
            dataset["Censor_Count"]
            .fillna(0)
            .astype(int)
        )

        # ------------------------------------------------------
        # MERGE SAP
        # ------------------------------------------------------

        dataset = dataset.merge(
            sap_df,
            left_on="UnitId",
            right_on="UnitID",
            how="left"
        )

        # ------------------------------------------------------
        # EVENT FINAL FROM CIM
        # ------------------------------------------------------

        dataset["Event_Final"] = np.where(
            dataset["Failure_Count"] > 0,
            1,
            0
        )

        # ------------------------------------------------------
        # SAP OVERRIDE
        # ActualStart > RemovedDate
        # ------------------------------------------------------

        sap_failure_mask = (
            dataset["ActualStart"].notna()
        ) & (
            dataset["RemovedDate"].notna()
        ) & (
            dataset["ActualStart"]
            >
            dataset["RemovedDate"]
        )

        dataset.loc[
            sap_failure_mask,
            "Event_Final"
        ] = 1

        # ------------------------------------------------------
        # END DATE
        # ------------------------------------------------------

        dataset["EndDate"] = np.where(
            dataset["Event_Final"] == 1,
            dataset["RemovedDate"],
            ANALYSIS_DATE
        )

        dataset["EndDate"] = pd.to_datetime(
            dataset["EndDate"]
        )

        # ------------------------------------------------------
        # DAYS
        # ------------------------------------------------------

        dataset["Days"] = (
            dataset["EndDate"]
            -
            dataset["FirstMWh"]
        ).dt.days

        
            # Remove rows without FirstMWh

        dataset = dataset[
            dataset["FirstMWh"].notna()
        ].copy()

        # Remove rows where Days could not be calculated

        dataset = dataset[
            dataset["Days"].notna()
        ].copy()

        # Keep only positive ages

        dataset = dataset[
            dataset["Days"] > 0
        ].copy()
        
        # ------------------------------------------------------
        # SUMMARY
        # ------------------------------------------------------

        # One row per turbine

        population = dataset["UnitId"].nunique()

        failures = dataset.loc[
            dataset["Event_Final"] == 1,
            "UnitId"
        ].nunique()

        censored = dataset.loc[
            dataset["Event_Final"] == 0,
            "UnitId"
        ].nunique()
        print(f"Population : {population}")
        print(f"Failures   : {failures}")
        print(f"Censored   : {censored}")

        summary_rows.append(
            {
                "Country":
                    dataset["Country"].iloc[0],
                "SBU":
                    dataset["SBU"].iloc[0],
                "ParkName":
                    dataset["ParkName"].iloc[0],    
                "EngineeringSystem":
                    cim_sec["EngineeringSystem"].iloc[0],
                "ServiceEventCode": sec,
                "Population": population,
                "Failures": failures,
                "Censored": censored
            }
        )

        # ------------------------------------------------------
        # OUTPUT COLUMNS
        # ------------------------------------------------------

        dataset = dataset[
            [
                "Country",
                "SBU",
                "ParkName",
                "EngineeringSystem",
                "ServiceEventCode",
                "UnitId",
                "FirstMWh",
                "RemovedDate",
                "Failure_Count",
                "Censor_Count",
                "Event_Final",
                "EndDate",
                "Days"
            ]
        ]

        all_results.append(dataset)

# ==========================================================
# FINAL DATASET
# ==========================================================
    print("SERVICE CODES FOUND:")
    print(service_codes)

    print("NUMBER OF DATASETS:")
    print(len(all_results))

    for i, df in enumerate(all_results):
        print(
            f"Dataset {i+1}:",
            df["ServiceEventCode"].unique()
        )
        final_df = pd.concat(
            all_results,
            ignore_index=True
        )

    # keep only unique turbine records

    final_df = (
        final_df
        .sort_values(
            ["ServiceEventCode", "UnitId"]
        )
        .drop_duplicates(
            subset=[
                "ServiceEventCode",
                "UnitId"
            ],
            keep="first"
        )
    )
    print(
    final_df["ServiceEventCode"]
    .value_counts(dropna=False)
    )
    # ==========================================================
    # FINAL SUMMARY
    # ==========================================================

    service_summary = pd.DataFrame(
        summary_rows
    )

    service_summary = service_summary.sort_values(
        "Failures",
        ascending=False
    )

    print("\n")
    print("=" * 80)
    print("SERVICE EVENT CODE SUMMARY")
    print("=" * 80)
    print(service_summary)

# ==========================================================
# EXPORT
# ==========================================================
    print("Distinct Farms:")
    print(
        sorted(
            df["ParkName"]
            .dropna()
            .unique()
        )
    )

    print(
        "Farm Count:",
        df["ParkName"].nunique()
    )

    
   
    from sqlalchemy import text

    with engine.connect() as conn:

        count = conn.execute(
            text(
                "select count(*) from cff.weibull_input"
            )
        ).scalar()

        print(
            "Rows inserted into cff.weibull_input:",
            count
        )

    print("FINAL DF SHAPE")
    print(final_df.shape)

    print("SUMMARY SHAPE")
    print(service_summary.shape)
    print("Writing to DB...")
    final_df.to_sql(
        "weibull_input",
        engine,
        schema="cff",
        if_exists="replace",
        index=False
    )

    print("weibull_input loaded")


    service_summary.to_sql(
        "service_summary",
        engine,
        schema="cff",
        if_exists="replace",
        index=False
    )

    return True

if __name__ == "__main__":
    create_dataset()

