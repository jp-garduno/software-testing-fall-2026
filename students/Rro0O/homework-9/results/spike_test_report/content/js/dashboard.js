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

    var data = {"OkPercent": 99.21349021581828, "KoPercent": 0.7865097841817152};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.6996476436166866, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.6909025787965616, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [0.692296759522456, 500, 1500, "GET /posts"], "isController": false}, {"data": [0.6806784660766961, 500, 1500, "PUT /posts/{id}"], "isController": false}, {"data": [0.6912704045422285, 500, 1500, "POST /posts"], "isController": false}, {"data": [0.683861459100958, 500, 1500, "GET /posts/{newId} (correlated)"], "isController": false}, {"data": [0.687332259796028, 500, 1500, "GET /posts/{id}"], "isController": false}, {"data": [1.0, 500, 1500, "POST /login"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 15893, 125, 0.7865097841817152, 493.8700685836544, 0, 5008, 630.0, 881.0, 950.0, 1125.0, 66.93508648537099, 470.4242581449867, 12.364886349757201], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 2792, 24, 0.8595988538681948, 523.0379656160464, 15, 5003, 644.5, 890.0, 957.3999999999996, 3874.380000000022, 11.8447120911941, 138.10077007067795, 1.947324877395351], "isController": false}, {"data": ["GET /posts", 3518, 34, 0.9664582148948266, 512.1591813530415, 0, 5003, 636.0, 878.0999999999999, 960.0499999999997, 4611.259999999981, 14.967919808029409, 323.91350254588656, 2.2582311858608892], "isController": false}, {"data": ["PUT /posts/{id}", 678, 6, 0.8849557522123894, 521.4557522123896, 0, 5003, 660.5, 888.2, 976.0999999999999, 1939.170000000141, 2.9205506831848647, 0.8273236187152162, 1.069432437765994], "isController": false}, {"data": ["POST /posts", 1409, 9, 0.63875088715401, 500.5635202271113, 0, 5003, 643.0, 878.0, 941.5, 1087.9, 6.016559416193042, 1.7734225213184334, 2.186086866478498], "isController": false}, {"data": ["GET /posts/{newId} (correlated)", 1357, 13, 0.9579955784819455, 508.988946204864, 0, 5003, 649.0, 886.0, 955.0, 1081.0, 5.8714087919695395, 1.7144984545366044, 0.9164019908489096], "isController": false}, {"data": ["GET /posts/{id}", 5589, 39, 0.6977992485238862, 507.31901950259396, 0, 5008, 643.0, 886.0, 951.0, 1101.5000000000018, 23.723216408027437, 7.961691982325376, 3.6994654025815814], "isController": false}, {"data": ["POST /login", 550, 0, 0.0, 3.698181818181812, 0, 28, 1.0, 13.0, 19.449999999999932, 23.0, 9.382623381497467, 2.280700503463041, 1.7492628509954111], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["404/Not Found", 3, 2.4, 0.018876234820361167], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 122, 97.6, 0.7676335493613541], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 15893, 125, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 122, "404/Not Found", 3, "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /posts/{id}/comments", 2792, 24, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 24, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /posts", 3518, 34, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 34, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["PUT /posts/{id}", 678, 6, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 6, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["POST /posts", 1409, 9, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 9, "", "", "", "", "", "", "", ""], "isController": false}, {"data": ["GET /posts/{newId} (correlated)", 1357, 13, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 10, "404/Not Found", 3, "", "", "", "", "", ""], "isController": false}, {"data": ["GET /posts/{id}", 5589, 39, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 39, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
