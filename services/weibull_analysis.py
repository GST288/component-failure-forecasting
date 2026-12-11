##Final

import pandas as pd
import numpy as np
from datetime import datetime

from lifelines import WeibullFitter
from scipy.special import gamma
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

# =====================================================
# INPUT
# =====================================================
def run_weibull():
    
    df = pd.read_sql(
        "select * from cff.weibull_input",
        engine
    )
    print(df.columns.tolist())
# =====================================================
# CUSTOMER EVENT LOGIC
# Event_Final = 0 => FAILURE
# Event_Final = 1 => CENSORED
#
# lifelines requires:
# 1 => FAILURE
# 0 => CENSORED
# =====================================================

    df["Failure_Event"] = np.where(
        df["Event_Final"] == 0,
        1,
        0
    )

    

    # =====================================================
    # OUTPUT TABLES
    # =====================================================

    all_stats = []
    all_survival = []
    all_forecasts = []

    # =====================================================
    # SERVICE EVENTS
    # =====================================================

    group_cols = [
        "Country",
        "SBU",
        "ParkName",
        "EngineeringSystem",
        "ServiceEventCode"
    ]

    for keys, temp in df.groupby(group_cols):

        country = keys[0]

        sbu = keys[1]

        parkname = keys[2]

        engineering_system = keys[3]

        service_event = keys[4]    

        population = temp["UnitId"].nunique()

        failures = int(
            (temp["Failure_Event"] == 1).sum()
        )

        censored = int(
            (temp["Failure_Event"] == 0).sum()
        )

        
        if failures < 3:

            print(
                f"Skipped - not enough failures ({failures})"
            )

            all_stats.append({
                "Country":country,
                "EngineeringSystem":engineering_system,
                "ServiceEventCode": service_event,
                "SBU": sbu,
                "ParkName": parkname,
                "Population": population,
                "Failures": failures,
                "Censored": censored,
                "Shape_Beta": np.nan,
                "Scale_Eta": np.nan,
                "Mean_MTTF": np.nan,
                "Median": np.nan,
                "StdDev": np.nan,
                "IQR": np.nan,
                "Correlation": np.nan
            })

            continue

        # =================================================
        # WEIBULL FIT
        # =================================================

        wf = WeibullFitter()

        try:

            wf.fit(
                durations=temp["Days"],
                event_observed=temp["Failure_Event"]
            )
            beta = float(wf.rho_)
            eta = float(wf.lambda_)

        except Exception as e:

            print(
                f"Weibull failed for "
                f"{parkname} - "
                f"{service_event}"
            )

            print(e)
            fallback_eta = float(
                temp["Days"].mean()
            )
            fallback_median = float(
                temp["Days"].median()
            )
            fallback_std = (
                float(temp["Days"].std())
                if len(temp) > 1
                and pd.notna(temp["Days"].std())
                else 0.0
            )
            fallback_iqr = float(
                temp["Days"].quantile(0.75)
                -
                temp["Days"].quantile(0.25)
            )

            
            all_stats.append({
                "Country": country,
                "SBU": sbu,
                "ParkName": parkname,
                "EngineeringSystem": engineering_system,
                "ServiceEventCode": service_event,
                "Population": population,
                "Failures": failures,
                "Censored": censored,
                "Shape_Beta": 1.5,
                "Scale_Eta": fallback_eta,
                "Mean_MTTF": fallback_eta,
                "Median": fallback_median,
                "StdDev": fallback_std,
                "IQR": fallback_iqr,
                "Correlation": 1.0
            })

            continue
        
        # =================================================
        # STATISTICS
        # =================================================

        mean_life = eta * gamma(
            1 + 1 / beta
        )

        variance = (
            eta ** 2
        ) * (
            gamma(1 + 2 / beta)
            -
            gamma(1 + 1 / beta) ** 2
        )

        stdev = np.sqrt(
            variance
        )

        median = eta * (
            np.log(2)
        ) ** (
            1 / beta
        )

        q1 = eta * (
            -np.log(0.75)
        ) ** (
            1 / beta
        )

        q3 = eta * (
            -np.log(0.25)
        ) ** (
            1 / beta
        )

        iqr = q3 - q1

        # =================================================
        # CORRELATION
        # =================================================

        failure_days = np.sort(
            temp.loc[
                temp["Failure_Event"] == 1,
                "Days"
            ].values
        )

        n = len(failure_days)

        median_rank = np.array([
            (i - 0.3) / (n + 0.4)
            for i in range(1, n + 1)
        ])

        x = np.log(failure_days)

        y = np.log(
            -np.log(1 - median_rank)
        )

        intercept = -beta * np.log(eta)

        y_fit = beta * x + intercept

        correlation = np.corrcoef(
            y,
            y_fit
        )[0, 1]

        # =================================================
        # SURVIVAL TABLE
        # =================================================

        #years = np.arange(1, 21)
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

        survival_table = pd.DataFrame({
            "Country":country,
            "EngineeringSystem":engineering_system,
            "ServiceEventCode": service_event,
            "SBU": sbu,
            "ParkName": parkname,
            "Year": forecast_years,
            "Days": days,
            "Survival": survival,
            "CFP": cfp
        })

        all_survival.append(
            survival_table
        )

        # =================================================
        # FORECAST
        # =================================================

        remaining_population = population

        prev_cfp = 0

        forecast_rows = []

        for year, cfp_value in zip(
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
                "Country":
                    country,
                "EngineeringSystem":
                    engineering_system,    
                "ServiceEventCode":
                    service_event,
                "SBU": sbu,
                "ParkName": parkname,
                "Year":
                    year,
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
                    ),
                    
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

        all_forecasts.append(
            forecast_df
        )

        # =================================================
        # SUMMARY
        # =================================================

        all_stats.append({
            "Country":
                country,
            "EngineeringSystem":
                engineering_system,
            "ServiceEventCode":
                service_event,
            "SBU": sbu,
            "ParkName": parkname,
            "Population":
                population,
            "Failures":
                failures,
            "Censored":
                censored,
            "Shape_Beta":
                beta,
            "Scale_Eta":
                eta,
            "Mean_MTTF":
                mean_life,
            "Median":
                median,
            "StdDev":
                stdev,
            "IQR":
                iqr,
            "Correlation":
                correlation
        })

    # =====================================================
    # FINAL TABLES
    # =====================================================
    #print("ALL STATS COUNT")
    #print(len(all_stats))

    #print("ALL SURVIVAL COUNT")
    #print(len(all_survival))

    #print("ALL FORECAST COUNT")
    #print(len(all_forecasts))

    stats_df = pd.DataFrame(all_stats)
    #print("STATS_DF SHAPE")
    #print(stats_df.shape)

    #print(stats_df.head())
    survival_final = pd.concat(all_survival,ignore_index=True)
    print(
        survival_final[
            ["Year", "Days"]
        ].head(20)
    )

    forecast_final = pd.concat(all_forecasts,ignore_index=True)

    print("\nWEIBULL PARAMETERS SAMPLE")

    print(
        stats_df[
            [
                "Country",
                "SBU",
                "ParkName",
                "ServiceEventCode"
            ]
        ].head(20)
    )

    #print(weibull_parameter.columns.tolist())
    #print(weibull_parameter.head())
    # =====================================================
    # EXPORT
    # =====================================================
    try:
            
        stats_df.to_sql(
            "weibull_parameters",
            engine,
            schema="cff",
            if_exists="replace",
            index=False
        )

        survival_final.to_sql(
            "survival_table",
            engine,
            schema="cff",
            if_exists="replace",
            index=False
        )

        forecast_final.to_sql(
            "forecast_table",
            engine,
            schema="cff",
            if_exists="replace",
            index=False
        )
    except Exception as e:
        print("DB ERROR")
        print(str(e))
#return True

if __name__ == "__main__":
    run_weibull()

