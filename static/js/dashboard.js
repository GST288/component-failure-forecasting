let survivalChart = null;
let cfpChart = null;
let forecastChart = null;
console.log("dashboard.js loaded");

/* =====================================
VERTICAL 50% LINE PLUGIN
===================================== */
function getVerticalLinePlugin(year){

    return {

        id: "verticalLine",

        afterDraw(chart){

            if(!year){
                return;
            }

            const labels =
                chart.data.labels;

            const index =
                labels.findIndex(
                    x => Number(x) === Number(year)
                );

            if(index === -1){
                return;
            }

            const meta =
                chart.getDatasetMeta(0);

            const point =
                meta.data[index];

            if(!point){
                return;
            }

            const x =
                point.x;

            const yTop =
                chart.chartArea.top;

            const yBottom =
                chart.chartArea.bottom;

            const ctx =
                chart.ctx;

            ctx.save();

            ctx.beginPath();

            ctx.setLineDash([8,8]);

            ctx.strokeStyle = "red";

            ctx.lineWidth = 2;

            ctx.moveTo(
                x,
                yTop
            );

            ctx.lineTo(
                x,
                yBottom
            );

            ctx.stroke();

            ctx.restore();

        }

    };

}

window.addEventListener(
    "load",
    async function () {

        console.log("Dashboard Loaded");

        const response =
            await fetch("/api/filters");

        const data =
            await response.json();
        console.log(data);
        
        const country =
            document.getElementById(
                "country"
            );

        const region =
            document.getElementById(
                "region"
            );

        const farm =
            document.getElementById(
                "farm"
            );    

        const yearDropdown =
            document.getElementById(
                "year"
            );

            
        const component =
            document.getElementById(
                "component"
            );

        const subcomponent =
            document.getElementById(
                "subcomponent"
            );

        const yearResponse =
            await fetch(
                "/api/years"
            );

        const years =
            await yearResponse.json();
        
  
        
        yearDropdown.innerHTML = "";

        yearDropdown.add(
            new Option("All", "All")
        );

        years.forEach(y => {

            yearDropdown.add(
                new Option(y, y)
            );

        });
        region.innerHTML = "";
        region.add(
            new Option("All", "All")
        );

        data.regions.forEach(x => {
            region.add(
                new Option(x, x)
            );
        });


        farm.innerHTML = "";
        farm.add(
            new Option("All", "All")
        );
        data.farms.forEach(x => {

            farm.add(
                new Option(x, x)
            );

        });

        country.innerHTML = "";
        country.add(
            new Option("All", "All")
        );
        data.countries.forEach(x => {

            country.add(
                new Option(x, x)
            );

        });

        component.innerHTML = "";
        component.add(
            new Option("All", "All")
        );
        data.components.forEach(x => {

            component.add(
                new Option(x, x)
            );

        });

       
        subcomponent.innerHTML = "";
        subcomponent.add(
            new Option("All", "All")
        );
        data.subcomponents.forEach(x => {

            subcomponent.add(
                new Option(x, x)
            );

        });

         component.dispatchEvent(
            new Event("change")
        );

        

    }
);
document
.getElementById("component")
.addEventListener(
    "change",
    async function () {

        const component =
            this.value;

        const response =
            await fetch(
                `/api/subcomponents?component=${component}`
            );

        const data =
            await response.json();

        console.log(
            "Subcomponents:",
            data
        );

        const subcomponent =
            document.getElementById(
                "subcomponent"
            );

        subcomponent.innerHTML = "";

        data.forEach(x => {

            subcomponent.add(
                new Option(x, x)
            );

        });

    }
);
document
.getElementById("analyzeBtn")
.addEventListener(
    "click",
    analyzeServiceEvent
);
/* ==========================================
   GENERATE DATASET
========================================== */

document
.getElementById("generateDatasetBtn")
.addEventListener(
    "click",
    async function () {

        try {

            console.log(
                "Generate Dataset Clicked"
            );

            const response =
                await fetch(
                    "/generate-dataset"
                );

            const result =
                await response.json();

            console.log(result);

            alert(
                "Dataset Generated Successfully"
            );

        }
        catch(error){

            console.error(error);

            alert(
                "Dataset Generation Failed"
            );

        }

    }
);

/* ==========================================
   RUN WEIBULL
========================================== */

document
.getElementById("runWeibullBtn")
.addEventListener(
    "click",
    async function () {

        try {

            console.log(
                "Run Weibull Clicked"
            );

            const response =
                await fetch(
                    "/run-weibull"
                );

            const result =
                await response.json();

            console.log(result);

            if(
                result.status === "success"
            ){

                alert(
                    "Weibull Analysis Completed"
                );

            }
            else{

                alert(
                    result.error
                );

            }

        }
        catch(error){

            console.error(error);

            alert(
                "Run Weibull Failed"
            );

        }

    }
);


async function loadFilterOptions(){

    const response =
        await fetch(
            `/api/filter-options?region=${
                document.getElementById("region").value
            }&country=${
                document.getElementById("country").value
            }&farm=${
                document.getElementById("farm").value
            }`
        );

    const data =
        await response.json();

    updateDropdown(
        "country",
        data.countries
    );

    updateDropdown(
        "farm",
        data.farms
    );

    updateDropdown(
        "component",
        data.components
    );

    updateDropdown(
        "subcomponent",
        data.subcomponents
    );

}

function updateDropdown(
    id,
    values
){

    const dropdown =
        document.getElementById(id);

    const current =
        dropdown.value;

    dropdown.innerHTML = "";

    dropdown.add(
        new Option(
            "All",
            "All"
        )
    );

    values.forEach(v => {

        dropdown.add(
            new Option(v, v)
        );

    });

    if(values.includes(current)){

        dropdown.value = current;

    }

}


async function analyzeServiceEvent(){

    const serviceEvent =
        document.getElementById(
            "subcomponent"
        ).value;

    if(!serviceEvent){

        alert(
            "Please select a Service Event Code"
        );

        return;
    }

    try{


        const components =
            Array.from(
                document.getElementById(
                    "component"
                ).selectedOptions
            ).map(
                x => x.value
            );

        const subcomponents =
            Array.from(
                document.getElementById(
                    "subcomponent"
                ).selectedOptions
            ).map(
                x => x.value
            );


        const response = await fetch(
            "/api/analyze",
            {
                method:"POST",

                headers:{
                    "Content-Type":
                    "application/json"
                },

        
                body: JSON.stringify({

                    country:
                        document.getElementById(
                            "country"
                        ).value,

                    region:
                        document.getElementById(
                            "region"
                        ).value,    

                    component:
                        document.getElementById(
                        "component"
                        ).value,
                    subcomponent:
                        document.getElementById(
                        "subcomponent"
                        ).value,
                    
                    farm:
                        document.getElementById(
                        "farm"
                        ).value,
                    year:
                        document.getElementById(
                        "year"
                        ).value    

                })
                
            }
        );

        console.log("Status:", response.status);
        const result = await response.json();
        console.log(result);
        /* ==========================
           KPI CARDS
        ========================== */

        document.getElementById(
            "population"
        ).innerText =
        result.population;
        
        document.getElementById(
            "failures"
        ).innerText =
        result.failures;

        document.getElementById(
            "censored"
        ).innerText =
        result.censored;

        document.getElementById(
            "beta"
        ).innerText =
        result.beta !== null
            ? result.beta.toFixed(3)
            : "N/A";

        document.getElementById(
            "eta"
        ).innerText =
        Number(result.eta).toFixed(1);

        document.getElementById(
            "mean"
        ).innerText =
        Number(result.mean).toFixed(1);

        document.getElementById(
            "median"
        ).innerText =
        Number(result.median).toFixed(1);

        document.getElementById(
            "stddev"
        ).innerText =
        Number(result.stddev).toFixed(1);

        document.getElementById(
            "iqr"
        ).innerText =
        Number(result.iqr).toFixed(1);

        if(
            document.getElementById(
                "correlation"
            )
        ){
            document.getElementById(
                "correlation"
            ).innerText =
            Number(
                result.correlation
            ).toFixed(4);
        }

        createSurvivalChart(result);

        createCFPChart(result);
        createForecastFailureChart(result);

        populateForecastTable(result);

    }
    catch(error){

        console.error(error);

        alert(
            "Failed to analyze data."
        );

    }

}



function createForecastFailureChart(result) {

    const ctx =
        document.getElementById(
            "forecastFailureChart"
        );

    if (!ctx) {
        return;
    }

    const labels =
        result.forecast.map(
            x => x.Year
        );

    const failures =
        result.forecast.map(
            x => x.Expected_Failures
        );

    if (forecastChart) {
        forecastChart.destroy();
    }

    forecastChart =
        new Chart(ctx, {

            type: "line",

            data: {

                labels: labels,

                datasets: [
                    {
                        label: "Expected Failures",

                        data:
                            result.forecast.map(
                                x => x.Expected_Failures
                            ),

                        borderColor: "#00b8a9",

                        backgroundColor: "#00b8a9",

                        tension: 0.4,

                        borderWidth: 3,

                        fill: false
                    }
                ]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false
            }

        });

}

/* =====================================
   SURVIVAL CHART
===================================== */

function createSurvivalChart(result){

    const ctx =
        document.getElementById(
            "survivalChart"
        );

    if(survivalChart){
        survivalChart.destroy();
    }

    const survivallinePlugin =
        getVerticalLinePlugin(
            result.fifty_failure_year
        );

    survivalChart =
        new Chart(ctx,{
            type:"line",

            data:{
                labels:
                    result.years,

                datasets:[
                    {
                        label:
                        "Survival Probability",

                        data:
                        result.survival,

                        borderColor:
                        "#004990",

                        backgroundColor:
                        "rgba(0,73,144,0.20)",

                        fill:true,

                        borderWidth:3,

                        tension:0.3
                    },
                    

                ]
            },

            options:{
                responsive:true,
                maintainAspectRatio:false,

                plugins:{
                    legend:{
                        display:true
                    }
                },
                
                scales:{

                    x:{
                        title:{
                        display:true,
                        text:"Years in Service"
                        }
                    },    
                    y:{
                        min:0,
                        max:1,
                        title:{
                            display:true,
                            text:"Survival Probability"
                        }
                    }
                }
            },
            plugins:[
                survivallinePlugin
            ]
        });
}

/* =====================================
   CFP CHART
===================================== */

function createCFPChart(result){

    const ctx =
        document.getElementById(
            "cfpChart"
        );
    
    if(cfpChart){
        cfpChart.destroy();
    }
    
    const cfpLinePlugin =
        getVerticalLinePlugin(
            result.fifty_failure_year
            );

    cfpChart =
        new Chart(ctx,{
            type:"line",

            data:{
                labels:
                    result.years,

                datasets:[
                    {
                        label:
                        "Cumulative Failure Probability",

                        data:
                        result.cfp,

                        borderColor:
                        "#ff5722",

                        backgroundColor:
                        "rgba(255,87,34,0.20)",

                        fill:true,

                        borderWidth:3,

                        tension:0.3,

                    }
                ]
            },

            options:{
                responsive:true,
                maintainAspectRatio:false,

                plugins:{
                    legend:{
                        display:true
                    }        

                },

                scales:{
                    x:{
                        title:{
                            display:true,
                            text:"Years in Service"
                        }
                    },
                    y:{
                        min:0,
                        max:1,

                    title:{
                        display:true,
                        text:"Cumulative Failure Probability"
                    }    
                    }
                }
            },    
            plugins:[
                cfpLinePlugin
            ]    
            
        });
}

/* =====================================
   FORECAST TABLE
===================================== */

function populateForecastTable(result){

    const tbody =
        document.querySelector(
            "#forecastTable tbody"
        );

    tbody.innerHTML = "";

    result.forecast.forEach(row => {

        const tr =
            document.createElement(
                "tr"
            );

        tr.innerHTML = `
            <td>${row.Year}</td>
            <td>${row.Population_Start}</td>
            <td>${row.Cumulative_Failure_Probability}</td>
            <td>${row.Yearly_Failure_Rate}</td>
            <td>${row.Expected_Failures}</td>
        `;

        tbody.appendChild(tr);

    });

}