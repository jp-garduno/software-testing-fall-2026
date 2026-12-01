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

    var data = {"OkPercent": 82.82694848084545, "KoPercent": 17.17305151915456};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.806032584764421, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.9158333333333334, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [0.805, 500, 1500, "GET /posts"], "isController": false}, {"data": [0.7313432835820896, 500, 1500, "GET /posts/{id}"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 2271, 390, 17.17305151915456, 360.0052840158521, 28, 5064, 48.0, 1055.0, 1064.0, 5046.0, 12.905902276576157, 141.61458769911516, 1.6922325371094415], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 600, 0, 0.0, 279.90000000000003, 30, 5064, 46.0, 1047.0, 1058.9499999999998, 5049.0, 39.67991534951392, 100.80138704037431, 5.498936185602804], "isController": false}, {"data": ["GET /posts", 800, 156, 19.5, 323.76874999999984, 28, 5058, 47.0, 1053.0, 1061.9499999999998, 5024.410000000016, 29.906542056074766, 833.6630768107476, 3.796728971962617], "isController": false}, {"data": ["GET /posts/{id}", 871, 234, 26.865671641791046, 448.4695752009185, 28, 5053, 50.0, 1058.8000000000002, 1162.3999999999953, 5046.28, 4.949819851562233, 6.2207895896792555, 0.6425302419927713], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["The operation lasted too long: It took 1,080 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,065 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, 3.3333333333333335, 0.5724350506384852], "isController": false}, {"data": ["The operation lasted too long: It took 3,039 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 3,064 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,033 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 3,085 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,066 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 3,080 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 5,042 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 1,070 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 3,065 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 17, 4.358974358974359, 0.7485689123734038], "isController": false}, {"data": ["The operation lasted too long: It took 1,039 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,034 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 1,055 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, 3.58974358974359, 0.6164685160722149], "isController": false}, {"data": ["The operation lasted too long: It took 5,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,066 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 5,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 19, 4.871794871794871, 0.836635843240863], "isController": false}, {"data": ["The operation lasted too long: It took 1,056 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, 3.3333333333333335, 0.5724350506384852], "isController": false}, {"data": ["The operation lasted too long: It took 1,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, 3.58974358974359, 0.6164685160722149], "isController": false}, {"data": ["The operation lasted too long: It took 1,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 17, 4.358974358974359, 0.7485689123734038], "isController": false}, {"data": ["The operation lasted too long: It took 1,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 10, 2.5641025641025643, 0.44033465433729635], "isController": false}, {"data": ["The operation lasted too long: It took 3,073 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,056 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 1,332 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,076 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,051 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,059 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,072 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,079 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,059 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, 3.076923076923077, 0.5284015852047557], "isController": false}, {"data": ["The operation lasted too long: It took 3,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 1,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 8, 2.051282051282051, 0.3522677234698371], "isController": false}, {"data": ["The operation lasted too long: It took 5,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,040 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 1.5384615384615385, 0.26420079260237783], "isController": false}, {"data": ["The operation lasted too long: It took 3,069 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 10, 2.5641025641025643, 0.44033465433729635], "isController": false}, {"data": ["The operation lasted too long: It took 5,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,079 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,062 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 3,057 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,072 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,058 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, 3.3333333333333335, 0.5724350506384852], "isController": false}, {"data": ["The operation lasted too long: It took 1,037 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,103 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 2,080 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.7692307692307693, 0.13210039630118892], "isController": false}, {"data": ["The operation lasted too long: It took 1,069 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,036 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,063 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 1.2820512820512822, 0.22016732716864817], "isController": false}, {"data": ["The operation lasted too long: It took 1,068 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 527 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, 3.076923076923077, 0.5284015852047557], "isController": false}, {"data": ["The operation lasted too long: It took 1,031 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,051 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 15, 3.8461538461538463, 0.6605019815059445], "isController": false}, {"data": ["The operation lasted too long: It took 3,078 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,071 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,112 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 3,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,077 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,286 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,042 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, 2.3076923076923075, 0.3963011889035667], "isController": false}, {"data": ["The operation lasted too long: It took 5,058 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,057 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, 3.076923076923077, 0.5284015852047557], "isController": false}, {"data": ["The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 11, 2.8205128205128207, 0.484368119771026], "isController": false}, {"data": ["The operation lasted too long: It took 1,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 16, 4.102564102564102, 0.7045354469396742], "isController": false}, {"data": ["The operation lasted too long: It took 1,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, 3.076923076923077, 0.5284015852047557], "isController": false}, {"data": ["The operation lasted too long: It took 3,071 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,051 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, 2.3076923076923075, 0.3963011889035667], "isController": false}, {"data": ["The operation lasted too long: It took 3,055 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,033 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.5128205128205128, 0.08806693086745927], "isController": false}, {"data": ["The operation lasted too long: It took 1,061 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 1.2820512820512822, 0.22016732716864817], "isController": false}, {"data": ["The operation lasted too long: It took 3,283 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,035 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 2,074 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,067 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 5,039 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.2564102564102564, 0.044033465433729636], "isController": false}, {"data": ["The operation lasted too long: It took 1,038 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 1.0256410256410255, 0.17613386173491855], "isController": false}, {"data": ["The operation lasted too long: It took 1,064 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 1.2820512820512822, 0.22016732716864817], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 2271, 390, "The operation lasted too long: It took 1,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 19, "The operation lasted too long: It took 1,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 17, "The operation lasted too long: It took 1,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 17, "The operation lasted too long: It took 1,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 16, "The operation lasted too long: It took 1,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 15], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": ["GET /posts", 800, 156, "The operation lasted too long: It took 1,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, "The operation lasted too long: It took 1,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, "The operation lasted too long: It took 1,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 7, "The operation lasted too long: It took 1,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 7, "The operation lasted too long: It took 1,055 milliseconds, but should not have lasted longer than 500 milliseconds.", 6], "isController": false}, {"data": ["GET /posts/{id}", 871, 234, "The operation lasted too long: It took 1,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, "The operation lasted too long: It took 1,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, "The operation lasted too long: It took 1,059 milliseconds, but should not have lasted longer than 500 milliseconds.", 11, "The operation lasted too long: It took 1,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 10, "The operation lasted too long: It took 1,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 10], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
