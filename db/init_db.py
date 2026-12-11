from sqlalchemy import create_engine,text
from database import engine


DDL = """

CREATE TABLE IF NOT EXISTS cff.dim_turbines(
    UnitId VARCHAR(50),
    ParkName VARCHAR(255),
    MainPlatform VARCHAR(255),
    ShortUnitType VARCHAR(255),
    MKVersion VARCHAR(255),
    SBU VARCHAR(255),
    Country VARCHAR(255),
    CommissioningDate TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cff.cim_events(
    UnitId VARCHAR(50),
    EngineeringSystem VARCHAR(100),
    ServiceEventCode VARCHAR(255),
    FirstMWh TIMESTAMP,
    RemovedDate TIMESTAMP,
    Event INTEGER,
    MainPlatform VARCHAR(255),
    SBU VARCHAR(255)
);

CREATE TABLE IF NOT EXISTS cff.sap_material(
    UnitID VARCHAR(50),
    ParkName VARCHAR(255),
    SBU VARCHAR(255),
    Country VARCHAR(255),
    ShortUnitType VARCHAR(255),
    MKVersion VARCHAR(255),
    ActualStart TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cff.weibull_input(
    Country varchar(100),
    SBU varchar(10),
    ParkName varchar(100),
    EngineeringSystem varchar(100),
    ServiceEventCode varchar(255),
    UnitId varchar(50),
    FirstMWh timestamp,
    RemovedDate timestamp,
    Failure_Count integer,
    Censor_Count integer,
    Event_Final integer,
    EndDate timestamp,
    Days integer
);

CREATE TABLE IF NOT EXISTS cff.weibull_parameters(

    Country varchar(100),
    SBU varchar(10),
    ParkName varchar(100),
    EngineeringSystem varchar(100),
    ServiceEventCode varchar(255),

    Population integer,
    Failures integer,
    Censored integer,

    Shape_Beta float,
    Scale_Eta float,

    Mean_MTTF float,
    Median float,

    StdDev float,
    IQR float,

    Correlation float
);

CREATE TABLE IF NOT EXISTS cff.survival_table(

    Country varchar(100),
    SBU varchar(10),
    ParkName varchar(100),
    EngineeringSystem varchar(100),
    ServiceEventCode varchar(255),

    Year integer,
    Days float,

    Survival float,
    CFP float
);

CREATE TABLE IF NOT EXISTS cff.forecast_table(

    Country varchar(100),
    SBU varchar(10),
    ParkName varchar(100),
    EngineeringSystem varchar(100),
    ServiceEventCode varchar(255),

    Year integer,

    Population_Start float,
    Cumulative_Failure_Probability float,

    Yearly_Failure_Rate float,
    Expected_Failures float
);
CREATE TABLE IF NOT EXISTS cff.app_users (
    id serial primary key,
    username varchar(100) unique,
    password varchar(255),
    role varchar(50)
);
CREATE TABLE IF NOT EXISTS cff.login_history (
    login_id SERIAL PRIMARY KEY,
    username VARCHAR(100),
    login_time TIMESTAMP,
    logout_time TIMESTAMP,
    ip_address VARCHAR(100),
    browser_info TEXT,
    status VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS cff.service_summary(
    Country varchar(100),
    SBU varchar(10),
    ParkName varchar(100),
    EngineeringSystem varchar(100),
    ServiceEventCode varchar(255),
    Population integer,
    Failures integer,
    Censored integer
);



"""

with engine.begin() as conn:

    for stmt in DDL.split(";"):

        if stmt.strip():

            conn.execute(
                text(stmt)
            )

print("Tables Created")