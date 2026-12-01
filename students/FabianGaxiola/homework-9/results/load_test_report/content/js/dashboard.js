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

    var data = {"OkPercent": 66.97848456501403, "KoPercent": 33.02151543498597};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.6697848456501403, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.6524822695035462, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [0.654320987654321, 500, 1500, "GET /posts"], "isController": false}, {"data": [0.6860356138706654, 500, 1500, "GET /posts/{id}"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 2138, 706, 33.02151543498597, 556.5219831618334, 28, 6052, 42.0, 1058.0, 3050.0, 5041.0, 18.012401428860283, 172.55033176928876, 2.3539075795519646], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 423, 147, 34.751773049645394, 584.3380614657201, 31, 6049, 43.0, 1058.2, 3049.8, 5042.0, 3.6182297190953574, 9.26280908385226, 0.5013791560457795], "isController": false}, {"data": ["GET /posts", 648, 224, 34.5679012345679, 591.5092592592594, 28, 6052, 42.0, 1058.0, 3054.0, 5042.51, 5.462914566086091, 152.28192140421353, 0.6935340757726484], "isController": false}, {"data": ["GET /posts/{id}", 1067, 335, 31.39643861293346, 524.2464854732889, 28, 5072, 42.0, 1058.2, 3047.0, 5040.32, 9.09641173411538, 11.37913146904492, 1.1809014116701761], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["The operation lasted too long: It took 5,032 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 35, 4.957507082152975, 1.6370439663236669], "isController": false}, {"data": ["The operation lasted too long: It took 3,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,086 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,066 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 3,080 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,042 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 0.8498583569405099, 0.2806361085126286], "isController": false}, {"data": ["The operation lasted too long: It took 3,065 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,039 milliseconds, but should not have lasted longer than 500 milliseconds.", 24, 3.3994334277620397, 1.1225444340505144], "isController": false}, {"data": ["The operation lasted too long: It took 1,034 milliseconds, but should not have lasted longer than 500 milliseconds.", 11, 1.5580736543909348, 0.5144995322731525], "isController": false}, {"data": ["The operation lasted too long: It took 6,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,076 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,056 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, 1.274787535410765, 0.42095416276894293], "isController": false}, {"data": ["The operation lasted too long: It took 1,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 23, 3.2577903682719547, 1.0757717492984098], "isController": false}, {"data": ["The operation lasted too long: It took 1,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 31, 4.390934844192635, 1.449953227315248], "isController": false}, {"data": ["The operation lasted too long: It took 5,034 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 5,037 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 3,070 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 3,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,059 milliseconds, but should not have lasted longer than 500 milliseconds.", 11, 1.5580736543909348, 0.5144995322731525], "isController": false}, {"data": ["The operation lasted too long: It took 1,104 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,101 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,088 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,079 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 5,035 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 3,040 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,089 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,069 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,083 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 6,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,036 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, 1.9830028328611897, 0.6548175865294668], "isController": false}, {"data": ["The operation lasted too long: It took 1,063 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 3,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,084 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 5,040 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 3,084 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,112 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,147 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,030 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 3,035 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,074 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 36, 5.09915014164306, 1.6838166510757717], "isController": false}, {"data": ["The operation lasted too long: It took 5,036 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, 1.274787535410765, 0.42095416276894293], "isController": false}, {"data": ["The operation lasted too long: It took 1,093 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,074 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 3,055 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,141 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 6,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,035 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 1,064 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,065 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 5,038 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 0.8498583569405099, 0.2806361085126286], "isController": false}, {"data": ["The operation lasted too long: It took 1,110 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 3,064 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,033 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,049 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,060 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 0.8498583569405099, 0.2806361085126286], "isController": false}, {"data": ["The operation lasted too long: It took 1,087 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,055 milliseconds, but should not have lasted longer than 500 milliseconds.", 13, 1.841359773371105, 0.608044901777362], "isController": false}, {"data": ["The operation lasted too long: It took 3,054 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 5,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 5,080 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,066 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,050 milliseconds, but should not have lasted longer than 500 milliseconds.", 22, 3.1161473087818696, 1.028999064546305], "isController": false}, {"data": ["The operation lasted too long: It took 1,053 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, 1.9830028328611897, 0.6548175865294668], "isController": false}, {"data": ["The operation lasted too long: It took 3,056 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,031 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,140 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,059 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,120 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,075 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,072 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 5,105 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 30, 4.2492917847025495, 1.4031805425631432], "isController": false}, {"data": ["The operation lasted too long: It took 1,040 milliseconds, but should not have lasted longer than 500 milliseconds.", 21, 2.9745042492917846, 0.9822263797942001], "isController": false}, {"data": ["The operation lasted too long: It took 3,037 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 26, 3.68271954674221, 1.216089803554724], "isController": false}, {"data": ["The operation lasted too long: It took 1,062 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 3,057 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 3,072 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,058 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 0.8498583569405099, 0.2806361085126286], "isController": false}, {"data": ["The operation lasted too long: It took 1,037 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, 1.6997167138810199, 0.5612722170252572], "isController": false}, {"data": ["The operation lasted too long: It took 3,068 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,114 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 3,061 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,068 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 32, 4.53257790368272, 1.4967259120673526], "isController": false}, {"data": ["The operation lasted too long: It took 1,031 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,051 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 22, 3.1161473087818696, 1.028999064546305], "isController": false}, {"data": ["The operation lasted too long: It took 1,145 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,071 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,115 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,032 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 3,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 2, 0.28328611898017, 0.09354536950420954], "isController": false}, {"data": ["The operation lasted too long: It took 1,077 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,077 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 3,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 6, 0.8498583569405099, 0.2806361085126286], "isController": false}, {"data": ["The operation lasted too long: It took 3,038 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,042 milliseconds, but should not have lasted longer than 500 milliseconds.", 22, 3.1161473087818696, 1.028999064546305], "isController": false}, {"data": ["The operation lasted too long: It took 5,072 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,057 milliseconds, but should not have lasted longer than 500 milliseconds.", 4, 0.56657223796034, 0.18709073900841908], "isController": false}, {"data": ["The operation lasted too long: It took 1,164 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,048 milliseconds, but should not have lasted longer than 500 milliseconds.", 28, 3.9660056657223794, 1.3096351730589335], "isController": false}, {"data": ["The operation lasted too long: It took 1,051 milliseconds, but should not have lasted longer than 500 milliseconds.", 21, 2.9745042492917846, 0.9822263797942001], "isController": false}, {"data": ["The operation lasted too long: It took 3,058 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 5,033 milliseconds, but should not have lasted longer than 500 milliseconds.", 1, 0.141643059490085, 0.04677268475210477], "isController": false}, {"data": ["The operation lasted too long: It took 1,061 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,067 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 3,042 milliseconds, but should not have lasted longer than 500 milliseconds.", 5, 0.7082152974504249, 0.23386342376052385], "isController": false}, {"data": ["The operation lasted too long: It took 5,039 milliseconds, but should not have lasted longer than 500 milliseconds.", 3, 0.42492917847025496, 0.1403180542563143], "isController": false}, {"data": ["The operation lasted too long: It took 1,038 milliseconds, but should not have lasted longer than 500 milliseconds.", 21, 2.9745042492917846, 0.9822263797942001], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 2138, 706, "The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 36, "The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 35, "The operation lasted too long: It took 1,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 32, "The operation lasted too long: It took 1,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 31, "The operation lasted too long: It took 1,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 30], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /posts/{id}/comments", 423, 147, "The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, "The operation lasted too long: It took 1,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 9, "The operation lasted too long: It took 1,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 8, "The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 8, "The operation lasted too long: It took 1,052 milliseconds, but should not have lasted longer than 500 milliseconds.", 7], "isController": false}, {"data": ["GET /posts", 648, 224, "The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, "The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, "The operation lasted too long: It took 1,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 12, "The operation lasted too long: It took 1,040 milliseconds, but should not have lasted longer than 500 milliseconds.", 11, "The operation lasted too long: It took 1,046 milliseconds, but should not have lasted longer than 500 milliseconds.", 10], "isController": false}, {"data": ["GET /posts/{id}", 1067, 335, "The operation lasted too long: It took 1,041 milliseconds, but should not have lasted longer than 500 milliseconds.", 15, "The operation lasted too long: It took 1,047 milliseconds, but should not have lasted longer than 500 milliseconds.", 15, "The operation lasted too long: It took 1,044 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, "The operation lasted too long: It took 1,043 milliseconds, but should not have lasted longer than 500 milliseconds.", 14, "The operation lasted too long: It took 1,045 milliseconds, but should not have lasted longer than 500 milliseconds.", 14], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
