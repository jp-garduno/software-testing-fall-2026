/*
   Licensed to the Apache Software Foundation (ASF) under one or more
   contributor license agreements.  See the NOTICE file distributed with
   this work for additional information regarding copyright ownership.
   The ASF licenses this file to You under the Apache License, Version 2.0
   (the "License"); you may not use this file except in compliance with
   the License.  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/
var showControllersOnly = false;
var seriesFilter = "";
var filtersOnlySampleSeries = true;

/*
 * Add header in statistics table to group metrics by category
 * format
 *
 */
function summaryTableHeader(header) {
    var newRow = header.insertRow(-1);
    newRow.className = "tablesorter-no-sort";
    var cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Requests";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 3;
    cell.innerHTML = "Executions";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 7;
    cell.innerHTML = "Response Times (ms)";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Throughput";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 2;
    cell.innerHTML = "Network (KB/sec)";
    newRow.appendChild(cell);
}

/*
 * Populates the table identified by id parameter with the specified data and
 * format
 *
 */
function createTable(table, info, formatter, defaultSorts, seriesIndex, headerCreator) {
    var tableRef = table[0];

    // Create header and populate it with data.titles array
    var header = tableRef.createTHead();

    // Call callback is available
    if(headerCreator) {
        headerCreator(header);
    }

    var newRow = header.insertRow(-1);
    for (var index = 0; index < info.titles.length; index++) {
        var cell = document.createElement('th');
        cell.innerHTML = info.titles[index];
        newRow.appendChild(cell);
    }

    var tBody;

    // Create overall body if defined
    if(info.overall){
        tBody = document.createElement('tbody');
        tBody.className = "tablesorter-no-sort";
        tableRef.appendChild(tBody);
        var newRow = tBody.insertRow(-1);
        var data = info.overall.data;
        for(var index=0;index < data.length; index++){
            var cell = newRow.insertCell(-1);
            cell.innerHTML = formatter ? formatter(index, data[index]): data[index];
        }
    }

    // Create regular body
    tBody = document.createElement('tbody');
    tableRef.appendChild(tBody);

    var regexp;
    if(seriesFilter) {
        regexp = new RegExp(seriesFilter, 'i');
    }
    // Populate body with data.items array
    for(var index=0; index < info.items.length; index++){
        var item = info.items[index];
        if((!regexp || filtersOnlySampleSeries && !info.supportsControllersDiscrimination || regexp.test(item.data[seriesIndex]))
                &&
                (!showControllersOnly || !info.supportsControllersDiscrimination || item.isController)){
            if(item.data.length > 0) {
                var newRow = tBody.insertRow(-1);
                for(var col=0; col < item.data.length; col++){
                    var cell = newRow.insertCell(-1);
                    cell.innerHTML = formatter ? formatter(col, item.data[col]) : item.data[col];
                }
            }
        }
    }

    // Add support of columns sort
    table.tablesorter({sortList : defaultSorts});
}

$(document).ready(function() {

    // Customize table sorter default options
    $.extend( $.tablesorter.defaults, {
        theme: 'blue',
        cssInfoBlock: "tablesorter-no-sort",
        widthFixed: true,
        widgets: ['zebra']
    });

    var data = {"OkPercent": 99.90592662276576, "KoPercent": 0.09407337723424271};
    var dataset = [
        {
            "label" : "FAIL",
            "data" : data.KoPercent,
            "color" : "#FF6347"
        },
        {
            "label" : "PASS",
            "data" : data.OkPercent,
            "color" : "#9ACD32"
        }];
    $.plot($("#flot-requests-summary"), dataset, {
        series : {
            pie : {
                show : true,
                radius : 1,
                label : {
                    show : true,
                    radius : 3 / 4,
                    formatter : function(label, series) {
                        return '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">'
                            + label
                            + '<br/>'
                            + Math.round10(series.percent, -2)
                            + '%</div>';
                    },
                    background : {
                        opacity : 0.5,
                        color : '#000'
                    }
                }
            }
        },
        legend : {
            show : true
        }
    });

    // Creates APDEX table
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9993178717598908, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.9923664122137404, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts/{id}/comments (correlacionado)"], "isController": false}, {"data": [1.0, 500, 1500, "TX - Leer post y perfil del autor"], "isController": true}, {"data": [1.0, 500, 1500, "PUT /posts/{id}"], "isController": false}, {"data": [1.0, 500, 1500, "POST /posts"], "isController": false}, {"data": [1.0, 500, 1500, "TX - Navegar listado y comentarios"], "isController": true}, {"data": [1.0, 500, 1500, "GET /posts/{id}"], "isController": false}, {"data": [1.0, 500, 1500, "GET /users/{id} (correlacionado)"], "isController": false}]}, function(index, item){
        switch(index){
            case 0:
                item = item.toFixed(3);
                break;
            case 1:
            case 2:
                item = formatDuration(item);
                break;
        }
        return item;
    }, [[0, 0]], 3);

    // Create statistics table
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 1063, 1, 0.09407337723424271, 84.9557855127, 57, 1132, 72.0, 108.60000000000002, 167.5999999999999, 232.7199999999998, 8.948414034615125, 52.05916150971867, 2.06286414752256], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 131, 1, 0.7633587786259542, 88.27480916030531, 57, 1132, 71.0, 93.8, 184.39999999999998, 835.3600000000063, 1.1906601346991084, 2.947501601937777, 0.25561061664379264], "isController": false}, {"data": ["GET /posts", 169, 0, 0.0, 85.28994082840238, 64, 261, 74.0, 93.0, 194.0, 239.30000000000035, 1.4534883720930232, 40.404517532165954, 0.29523982558139533], "isController": false}, {"data": ["GET /posts/{id}/comments (correlacionado)", 166, 0, 0.0, 77.71084337349397, 58, 232, 69.5, 89.0, 96.30000000000001, 217.93000000000026, 1.4640642777135902, 3.6070101585996137, 0.31448476899094224], "isController": false}, {"data": ["TX - Leer post y perfil del autor", 235, 0, 0.0, 153.58723404255323, 60, 441, 141.0, 185.00000000000003, 283.4, 335.64, 1.9821354768511883, 5.094320457008747, 0.8044353180694844], "isController": true}, {"data": ["PUT /posts/{id}", 66, 0, 0.0, 119.92424242424244, 97, 203, 108.0, 173.0, 190.45, 203.0, 0.5811854421852573, 0.6167527804439904, 0.23212503907591514], "isController": false}, {"data": ["POST /posts", 67, 0, 0.0, 110.77611940298509, 96, 290, 104.0, 117.2, 124.79999999999995, 290.0, 0.5778302903812818, 0.6814486156867988, 0.2174190902838268], "isController": false}, {"data": ["TX - Navegar listado y comentarios", 168, 0, 0.0, 162.16071428571433, 69, 333, 149.5, 248.19999999999993, 280.54999999999995, 315.75000000000006, 1.4525081703584581, 43.91321972914613, 0.6033288942133112], "isController": true}, {"data": ["GET /posts/{id}", 235, 0, 0.0, 82.40425531914894, 58, 359, 69.0, 96.4, 191.39999999999998, 253.27999999999997, 1.9825033533833318, 2.3368066247247694, 0.40823223972261824], "isController": false}, {"data": ["GET /users/{id} (correlacionado)", 229, 0, 0.0, 73.04803493449782, 58, 227, 68.0, 88.0, 93.0, 195.49999999999994, 1.9731853587923072, 2.817428587815365, 0.40482544525918523], "isController": false}]}, function(index, item){
        switch(index){
            // Errors pct
            case 3:
                item = item.toFixed(2) + '%';
                break;
            // Mean
            case 4:
            // Mean
            case 7:
            // Median
            case 8:
            // Percentile 1
            case 9:
            // Percentile 2
            case 10:
            // Percentile 3
            case 11:
            // Throughput
            case 12:
            // Kbytes/s
            case 13:
            // Sent Kbytes/s
                item = item.toFixed(2);
                break;
        }
        return item;
    }, [[0, 0]], 0, summaryTableHeader);

    // Create error table
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,132 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 800 milisegundos.", 1, 100.0, 0.09407337723424271], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 1063, 1, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,132 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 800 milisegundos.", 1, "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /posts/{id}/comments", 131, 1, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,132 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 800 milisegundos.", 1, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
