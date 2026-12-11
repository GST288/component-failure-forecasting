import os
import pandas as pd
from flask import jsonify
from lifelines import WeibullFitter
from services.dataset_builder import create_dataset
from services.weibull_analysis import run_weibull
from datetime import datetime
from db.database import engine
import numpy as np
from sqlalchemy import text
from flask import (
    session,
    render_template,
    request,
    redirect,
    url_for
)


from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_file,
    flash
)

app = Flask(__name__)
app.secret_key = "weibull-secret-key"

# ==========================================
# FOLDERS
# ==========================================

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["OUTPUT_FOLDER"] = OUTPUT_FOLDER


# ==========================================
# HOME
# ==========================================

#####LOGIN

@app.route("/login")
def login_page():

    return render_template(
        "login.html"
    )

@app.route(
    "/do-login",
    methods=["POST"]
)
def do_login():

    username = request.form.get(
        "username"
    )

    password = request.form.get(
        "password"
    )

    user = pd.read_sql(
        """
        select *
        from cff.app_users
        where username=%(u)s
        and password = %(p)s
        """,
        
        engine,
        params={
            "u": username,
            "p": password
        }
    )


    if user.empty:

        pd.DataFrame([{
            "username": username,
            "login_time": datetime.now(),
            "logout_time": None,
            "status": "Failed"
        }]).to_sql(
            "login_history",
            engine,
            schema="cff",
            if_exists="append",
            index=False
        )

        return render_template(
            "login.html",
            error="Invalid credentials"
        )

    login_time = datetime.now()

    history_df = pd.DataFrame([{
        "username": username,
        "login_time": login_time,
        "logout_time": None,
        "status": "Success"
    }])

    history_df.to_sql(
        "login_history",
        engine,
        schema="cff",
        if_exists="append",
        index=False
    )
    session["username"] = username
    
    return redirect("/")

@app.route("/")
def home():
    if "username" not in session:

        return redirect(
            "/login"
        )

    return render_template(
        "index.html"
    )


# ==========================================
# DATASET GENERATION
# ==========================================

@app.route("/generate-dataset")
def generate_dataset():

    dim_file = "uploads/dim_turbines_india.xlsx"
    cim_file = "uploads/CIM.xlsx"
    sap_file = "uploads/SAP_material.xlsx"

    success = create_dataset(
        dim_file,
        cim_file,
        sap_file
    )

    return {
        "status": "success"
    }

# ==========================================
# RUN WEIBULL
# ==========================================

@app.route("/run-weibull")
def run_weibull_analysis():

    try:

        success = run_weibull()

        return jsonify({
            "status": "success" if success else "failed"
        })

    except Exception as e:

        print("RUN WEIBULL ERROR")
        print(str(e))

        return jsonify({
            "status": "failed",
            "error": str(e)
        }), 500
###Populate Filters

@app.route("/api/filters")
def get_filters():

    df = pd.read_sql(
        """
        SELECT DISTINCT
            "Country",
            "SBU",
            "ParkName",
            "EngineeringSystem"
        FROM cff.weibull_input
        """,
        engine
    )

    return jsonify({

        "regions":
            sorted(
                df["SBU"]
                .dropna()
                .unique()
                .tolist()
            ),

        "countries":
            sorted(
                df["Country"]
                .dropna()
                .unique()
                .tolist()
            ),

        "farms":
            sorted(
                df["ParkName"]
                .dropna()
                .unique()
                .tolist()
            ),

        "components":
            sorted(
                df["EngineeringSystem"]
                .dropna()
                .unique()
                .tolist()
            )   
    })
####Populate ServiceEventCode
@app.route("/api/years")
def get_years():

    years = pd.read_sql(
        """
        select distinct "Year"
        from cff.forecast_table
        order by "Year"
        """,
        engine
    )

    return jsonify(
        years["Year"]
        .tolist()
    )

@app.route('/api/subcomponents')
def get_subcomponents():

    component = request.args.get(
        "component"
    )

    cim_df = pd.read_excel(
        "uploads/CIM.xlsx"
    )

    data = cim_df[
        cim_df["EngineeringSystem"]
        == component
    ]

    service_events = sorted(
        data["ServiceEventCode"]
        .dropna()
        .unique()
        .tolist()
    )

    return jsonify(
        service_events
    )
@app.route(
    "/api/analyze",
    methods=["POST"]
)
def analyze():
    try:
        data = request.get_json()

        subcomponent = data["subcomponent"]

        country = data["country"]
        component = data["component"]
        year = data["year"]
        sbu = data["region"]
        parkname = data["farm"]
        #subcomponent = data["subcomponent"]
        input_df = pd.read_sql(
            """
            select *
            from cff.weibull_input
            """,
            engine
        )    
        
        if country != "All":

            input_df = input_df[
                input_df["Country"] == country
            ]

        if sbu != "All":

            input_df = input_df[
                input_df["SBU"] == sbu
            ]

        if parkname != "All":

            input_df = input_df[
                input_df["ParkName"] == parkname
            ]

        if component != "All":

            input_df = input_df[
                input_df["EngineeringSystem"] == component
            ]

        if subcomponent != "All":

            input_df = input_df[
                input_df["ServiceEventCode"] == subcomponent
            ]
        aggregate_mode = (
            country == "All"
            or parkname == "All"
            or component == "All"
            or subcomponent == "All"
        )

        if aggregate_mode:
            print("AFTER FILTERING")
            print("Rows:", len(input_df))

            print(
                "Farms:",
                input_df["ParkName"]
                .unique()
            )

            print(
                "Components:",
                input_df["EngineeringSystem"]
                .unique()
            )

            print(
                "Subcomponents:",
                input_df["ServiceEventCode"]
                .unique()
            )
            analysis_df = input_df.copy()

            if analysis_df.empty:
                return jsonify({
                    "error": "No data found"
                })

            
            stats_query = """
            select *
            from cff.weibull_parameters
            where 1=1
            """

            stats_params = {}

            if country != "All":
                stats_query += """
                and "Country" = %(country)s
                """
                stats_params["country"] = country

            if sbu != "All":
                stats_query += """
                and "SBU" = %(sbu)s
                """
                stats_params["sbu"] = sbu

            if parkname != "All":
                stats_query += """
                and "ParkName" = %(parkname)s
                """
                stats_params["parkname"] = parkname

            if component != "All":
                stats_query += """
                and "EngineeringSystem" = %(component)s
                """
                stats_params["component"] = component

            if subcomponent != "All":
                stats_query += """
                and "ServiceEventCode" = %(subcomponent)s
                """
                stats_params["subcomponent"] = subcomponent

            stats_df = pd.read_sql(
                stats_query,
                engine,
                params=stats_params
            )
            population = int(
                stats_df["Population"].sum()
            )

            failures = int(
                stats_df["Failures"].sum()
            )

            censored = int(
                stats_df["Censored"].sum()
            )

            analysis_df["Failure_Event"] = np.where(
                analysis_df["Event_Final"] == 0,
                1,
                0
            )

            wf = WeibullFitter()

            wf.fit(
                durations=
                    analysis_df["Days"],

                event_observed=
                    analysis_df["Failure_Event"]
            )

            beta = float(wf.rho_)

            eta = float(wf.lambda_)

            mean_mttf = float(
                analysis_df["Days"].mean()
            )

            median = float(
                analysis_df["Days"].median()
            )

            stddev = float(
                analysis_df["Days"].std()
            )

            iqr = float(
                analysis_df["Days"].quantile(0.75)
                -
                analysis_df["Days"].quantile(0.25)
            )

            correlation = 0.95

            from datetime import datetime

            start_year = datetime.now().year

            forecast_years = np.arange(
                start_year,
                start_year + 20
            )

            age_years = np.arange(
                1,
                21
            )

            days = age_years * 365.25

            survival = np.exp(
                -(days / eta) ** beta
            )

            cfp = 1 - survival

            failure_50 = np.where(
                survival <= 0.5
            )[0]

            fifty_failure_year = (
                int(
                    forecast_years[
                        failure_50[0]
                    ]
                )
                if len(failure_50) > 0
                else None
            )

            remaining_population = population

            prev_cfp = 0

            forecast_rows = []

            for year_value, cfp_value in zip(
                forecast_years,
                cfp
            ):

                yearly_failure_rate = (
                    cfp_value
                    -
                    prev_cfp
                )

                expected_failures = (
                    yearly_failure_rate
                    *
                    remaining_population
                )

                forecast_rows.append({

                    "Year":
                        int(year_value),

                    "Population_Start":
                        round(
                            remaining_population,
                            2
                        ),

                    "Cumulative_Failure_Probability":
                        round(
                            cfp_value,
                            4
                        ),

                    "Yearly_Failure_Rate":
                        round(
                            yearly_failure_rate,
                            4
                        ),

                    "Expected_Failures":
                        round(
                            expected_failures,
                            2
                        )
                })

                remaining_population = (
                    remaining_population
                    -
                    expected_failures
                )

                prev_cfp = cfp_value

            forecast_df = pd.DataFrame(
                forecast_rows
            )

            if year and year != "All":

                forecast_df = forecast_df[
                    forecast_df["Year"] == int(year)
                ]    

            return jsonify({

                "population":
                    population,

                "failures":
                    failures,

                "censored":
                    censored,

                "beta":
                    beta,

                "eta":
                    eta,

                "mean":
                    mean_mttf,

                "median":
                    median,

                "stddev":
                    stddev,

                "iqr":
                    iqr,

                "correlation":
                    correlation,

                "fifty_failure_year":
                    fifty_failure_year,

                "years":
                    forecast_years.tolist(),

                "survival":
                    survival.tolist(),

                "cfp":
                    cfp.tolist(),

                "forecast":
                    forecast_df.to_dict(
                        orient="records"
                    )
            })

        analysis_df = input_df.copy()
        print("ROWS:", len(analysis_df))

        print("COUNTRIES")
        print(
            analysis_df["Country"]
            .unique()
        )

        print("FARMS")
        print(
            analysis_df["ParkName"]
            .unique()[:10]
        )

        print("COMPONENTS")
        print(
            analysis_df["EngineeringSystem"]
            .unique()
        )

        print("SUBCOMPONENTS")
        print(
            analysis_df["ServiceEventCode"]
            .unique()
        )
        population = int(
            analysis_df["UnitId"].nunique()
        )

        failures = int(
            (analysis_df["Event_Final"] == 0).sum()
        )

        censored = int(
            (analysis_df["Event_Final"] == 1).sum()
        )

        analysis_df["Failure_Event"] = np.where(
            analysis_df["Event_Final"] == 0,
            1,
            0
        )

        wf = WeibullFitter()

        wf.fit(
            durations=analysis_df["Days"],
            event_observed=analysis_df["Failure_Event"]
        )

        beta = float(wf.rho_)
        eta = float(wf.lambda_)

        query = """
        select *
        from cff.weibull_parameters
        where 1=1
        """

        params = {}

        if country != "All":

            query += """
            and "Country" = %(country)s
            """

            params["country"] = country

        if sbu != "All":

            query += """
            and "SBU" = %(sbu)s
            """

            params["sbu"] = sbu
    
        if parkname != "All":

            query += """
            and "ParkName" = %(parkname)s
            """

            params["parkname"] = parkname

        if component != "All":

            query += """
            and "EngineeringSystem" = %(component)s
            """

            params["component"] = component  

        if subcomponent != "All":

            query += """
            and "ServiceEventCode" = %(subcomponent)s
            """

            params["subcomponent"] = subcomponent    

        stats_df = pd.read_sql(
            query,
            engine,
            params=params
        )
        
        survival_query = """
        select *
        from cff.survival_table
        where 1=1
        """

        survival_params = {}

        if country != "All":
            survival_query += """
            and "Country" = %(country)s
            """
            survival_params["country"] = country

        if sbu != "All":
            survival_query += """
            and "SBU" = %(sbu)s
            """
            survival_params["sbu"] = sbu

        if parkname != "All":
            survival_query += """
            and "ParkName" = %(parkname)s
            """
            survival_params["parkname"] = parkname

        if component != "All":
            survival_query += """
            and "EngineeringSystem" = %(component)s
            """
            survival_params["component"] = component

        if subcomponent != "All":
            survival_query += """
            and "ServiceEventCode" = %(subcomponent)s
            """
            survival_params["subcomponent"] = subcomponent

        survival_query += """
        order by "Year"
        """
        survival_df = pd.read_sql(
            survival_query,
            engine,
            params=survival_params
        )
        if year != "All":

            survival_df = survival_df[
                 survival_df["Year"] == int(year)
            ]
        
    
        
        failure_50 = survival_df[
            survival_df["Survival"] <= 0.5
        ].head(1)

        fifty_failure_year = (
            float(failure_50["Year"].iloc[0])
            if not failure_50.empty
            else None
        )
        

        forecast_query = """
        select *
        from cff.forecast_table
        where 1=1
        """

        forecast_params = {}

        if country != "All":
            forecast_query += """
            and "Country" = %(country)s
            """
            forecast_params["country"] = country

        if sbu != "All":
            forecast_query += """
            and "SBU" = %(sbu)s
            """
            forecast_params["sbu"] = sbu

        if parkname != "All":
            forecast_query += """
            and "ParkName" = %(parkname)s
            """
            forecast_params["parkname"] = parkname

        if component != "All":
            forecast_query += """
            and "EngineeringSystem" = %(component)s
            """
            forecast_params["component"] = component

        if subcomponent != "All":
            forecast_query += """
            and "ServiceEventCode" = %(subcomponent)s
            """
            forecast_params["subcomponent"] = subcomponent

        forecast_query += """
        order by "Year"
        """

        forecast_df = pd.read_sql(
            forecast_query,
            engine,
            params=forecast_params
        )
        if year != "All":

            forecast_df = (
                forecast_df
                .groupby("Year", as_index=False)
                .agg(
                    Population_Start=("Population_Start","sum"),
                    Expected_Failures=("Expected_Failures","sum"),
                    Cumulative_Failure_Probability=(
                        "Cumulative_Failure_Probability",
                        "mean"
                    ),
                    Yearly_Failure_Rate=(
                        "Yearly_Failure_Rate",
                        "mean"
                    )
                )
            )
            if year and year != "All":
                forecast_df = forecast_df[
                    forecast_df["Year"] == int(year)
                ]
            
    except Exception as e:
        print(e)

        return jsonify({
            "error": str(e)
        }), 500

    #row = stats_df.iloc[0]

    if stats_df.empty:
        return jsonify({
            "error": "No data found"
        })

    population = int(
        input_df["UnitId"].nunique()
    )

    failures = int(
        (input_df["Event_Final"] == 0).sum()
    )

    censored = int(
        (input_df["Event_Final"] == 1).sum()
    )
    row = stats_df.iloc[0]

    return jsonify({

        "population":
            population,

        "failures":
            failures,

        "censored":
            censored,

        "beta":
            float(row["Shape_Beta"]),

        "eta":
            float(row["Scale_Eta"]),

        "mean":
            float(row["Mean_MTTF"]),

        "median":
            float(row["Median"]),

        "stddev":
            float(row["StdDev"]),

        "iqr":
            float(row["IQR"]),

        "correlation":
            float(row["Correlation"]),

        "fifty_failure_year":
            fifty_failure_year,

        "years":
            survival_df["Year"].tolist(),

        "survival":
            survival_df["Survival"].tolist(),

        "cfp":
            survival_df["CFP"].tolist(),

        "forecast":
            forecast_df.to_dict(
                orient="records"
            )

    })
        
    
@app.route("/api/service-events")
def get_service_events():

    cim_df = pd.read_excel(
        "uploads/CIM.xlsx"
    )

    service_events = sorted(
        cim_df["ServiceEventCode"]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    return jsonify(service_events)
# ==========================================
# DOWNLOAD FILES
# ==========================================


# ==========================================
# HEALTH CHECK
# ==========================================

@app.route("/health")
def health():

    return {
        "status": "UP"
    }

@app.route("/logout")
def logout():

    username = session.get(
        "username"
    )

    if username:

        with engine.begin() as conn:

            conn.execute(
                text("""
                    UPDATE cff.login_history
                    SET logout_time = CURRENT_TIMESTAMP
                    WHERE username = :username
                    AND logout_time IS NULL
                """),
                {
                    "username": username
                }
            )

    session.clear()

    return redirect("/login")
# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=443,
        #debug=True
    )