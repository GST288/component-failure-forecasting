import pandas as pd
#from db.database import engine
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
dim_df = pd.read_excel(
    "/opt/cff/uploads/dim_turbines.xlsx"
)

cim_df = pd.read_excel(
    "/opt/cff/uploads/CIM.xlsx"
)

sap_df = pd.read_excel(
    "/opt/cff/uploads/SAP_material.xlsx"
)

dim_df.to_sql(
    "dim_turbines",
    engine,
    schema="cff",
    if_exists="replace",
    index=False
)

cim_df.to_sql(
    "cim_events",
    engine,
    schema="cff",
    if_exists="replace",
    index=False
)

sap_df.to_sql(
    "sap_material",
    engine,
    schema="cff",
    if_exists="replace",
    index=False
)

print("Source Data Loaded")