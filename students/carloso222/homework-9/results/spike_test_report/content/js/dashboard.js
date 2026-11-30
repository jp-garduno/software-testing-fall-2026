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

    var data = {"OkPercent": 100.0, "KoPercent": 0.0};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9921995377503852, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [1.0, 500, 1500, "POST /posts [base]"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts/{id} [base]"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts/{id}/comments [base]"], "isController": false}, {"data": [0.9973297730307076, 500, 1500, "GET /posts [base]"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts/{id} [burst]"], "isController": false}, {"data": [0.969172932330827, 500, 1500, "POST /posts [burst]"], "isController": false}, {"data": [1.0, 500, 1500, "GET /posts/{id}/comments [burst]"], "isController": false}, {"data": [1.0, 500, 1500, "PUT /posts/{id} [base]"], "isController": false}, {"data": [0.9780405405405406, 500, 1500, "GET /posts [burst]"], "isController": false}, {"data": [1.0, 500, 1500, "PUT /posts/{id} [burst]"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 10384, 0, 0.0, 71.50924499229554, 33, 1265, 47.0, 88.0, 141.0, 646.2999999999993, 43.596547207201155, 443.6910021506482, 11.187295391902898], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["POST /posts [base]", 184, 0, 0.0, 85.68478260869567, 69, 320, 77.0, 99.0, 143.75, 319.15, 0.7843939703976536, 0.999209744389878, 0.3687212846263045], "isController": false}, {"data": ["GET /posts/{id} [base]", 739, 0, 0.0, 48.783491204330176, 34, 374, 43.0, 57.0, 104.0, 143.80000000000007, 3.224891449019223, 3.7978566977046104, 0.6862977228840741], "isController": false}, {"data": ["GET /posts/{id}/comments [base]", 440, 0, 0.0, 47.397727272727224, 33, 231, 43.0, 55.0, 64.94999999999999, 139.48999999999972, 1.9351462134906081, 4.772401447731261, 0.4288322835714883], "isController": false}, {"data": ["GET /posts [base]", 749, 0, 0.0, 57.03604806408543, 37, 1238, 45.0, 62.0, 122.0, 266.0, 3.148064087691868, 87.5073577526332, 0.6609704871618668], "isController": false}, {"data": ["GET /posts/{id} [burst]", 2593, 0, 0.0, 49.454685692248326, 33, 323, 43.0, 61.0, 78.59999999999945, 232.05999999999995, 93.03243398392652, 109.54405547009544, 19.798410198855482], "isController": false}, {"data": ["POST /posts [burst]", 665, 0, 0.0, 124.72932330827065, 68, 1060, 78.0, 120.19999999999993, 586.0999999999998, 855.0400000000002, 23.334970875149132, 29.726249978068637, 10.97099330435469], "isController": false}, {"data": ["GET /posts/{id}/comments [burst]", 1526, 0, 0.0, 53.342070773263465, 33, 314, 43.0, 68.29999999999995, 106.0, 254.92000000000007, 56.422391481180206, 139.1948555239222, 12.50332910827849], "isController": false}, {"data": ["PUT /posts/{id} [base]", 183, 0, 0.0, 113.76502732240432, 71, 200, 114.0, 150.0, 155.59999999999997, 191.59999999999997, 0.798457188732591, 0.9233056032169534, 0.39153342230531607], "isController": false}, {"data": ["GET /posts [burst]", 2664, 0, 0.0, 94.81644144144146, 37, 1265, 51.0, 101.0, 420.75, 1044.6999999999998, 91.96037143153025, 2556.2479638794916, 19.30808579861231], "isController": false}, {"data": ["PUT /posts/{id} [burst]", 641, 0, 0.0, 95.42745709828394, 70, 418, 80.0, 141.0, 155.89999999999998, 350.58000000000004, 23.509132252622315, 27.199339378713418, 11.530751152992739], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": []}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 10384, 0, "", "", "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
