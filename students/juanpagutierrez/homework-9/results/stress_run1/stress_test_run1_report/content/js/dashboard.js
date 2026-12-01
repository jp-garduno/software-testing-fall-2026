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

    var data = {"OkPercent": 99.93651556226622, "KoPercent": 0.06348443773377715};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9991849970831475, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.9992693828433901, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [0.9996145610278373, 500, 1500, "GET /posts"], "isController": false}, {"data": [0.9986242476354257, 500, 1500, "PUT /posts/{id}"], "isController": false}, {"data": [1.0, 500, 1500, "POST /posts"], "isController": false}, {"data": [0.9988642208126178, 500, 1500, "GET /posts/{id}"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 58282, 37, 0.06348443773377715, 60.66837102364355, 36, 6640, 47.0, 93.0, 139.0, 190.0, 139.05139094336022, 356.68550624120223, 36.33319024520447], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 11634, 6, 0.05157297576070139, 52.6383015299984, 36, 2734, 46.0, 58.0, 79.0, 151.0, 28.050835810747273, 45.31680938545065, 6.544866791531946], "isController": false}, {"data": ["GET /posts", 11675, 4, 0.034261241970021415, 51.99391862955038, 37, 2762, 46.0, 58.0, 82.0, 153.0, 27.935300169884908, 218.33385627901202, 6.192688611878784], "isController": false}, {"data": ["PUT /posts/{id}", 5815, 7, 0.12037833190025796, 96.18366294067056, 75, 6640, 85.0, 107.0, 150.0, 210.0, 13.998319720178042, 14.98697502915815, 5.779010949652991], "isController": false}, {"data": ["POST /posts", 5826, 0, 0.0, 87.84637830415375, 73, 372, 83.0, 96.0, 119.0, 191.0, 14.02328066780278, 16.601289830112744, 5.504170758595458], "isController": false}, {"data": ["GET /posts/{id}", 23332, 20, 0.08571918395336876, 53.37519286816389, 36, 3219, 46.0, 60.0, 88.0, 154.0, 55.73258297065273, 62.90613553017853, 12.513696162980542], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["The operation lasted too long: It took 2,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,905 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,846 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,992 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,397 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,502 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,762 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,535 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,890 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,734 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,447 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,011 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 6,640 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,026 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,178 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,878 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,540 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,140 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,512 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,080 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,448 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 2, 5.405405405405405, 0.003431591228852819], "isController": false}, {"data": ["The operation lasted too long: It took 3,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,122 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,475 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,493 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,150 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,568 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,756 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 1,809 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}, {"data": ["The operation lasted too long: It took 2,322 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, 2.7027027027027026, 0.0017157956144264095], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 58282, 37, "The operation lasted too long: It took 2,448 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 2, "The operation lasted too long: It took 2,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,905 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 1,846 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /posts/{id}/comments", 11634, 6, "The operation lasted too long: It took 1,540 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,512 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 1,890 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,734 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 1,756 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1], "isController": false}, {"data": ["GET /posts", 11675, 4, "The operation lasted too long: It took 2,448 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 2, "The operation lasted too long: It took 2,762 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "", "", "", ""], "isController": false}, {"data": ["PUT /posts/{id}", 5815, 7, "The operation lasted too long: It took 1,535 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,447 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,122 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 6,640 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1], "isController": false}, {"data": [], "isController": false}, {"data": ["GET /posts/{id}", 23332, 20, "The operation lasted too long: It took 1,878 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,140 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1, "The operation lasted too long: It took 2,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.", 1], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
