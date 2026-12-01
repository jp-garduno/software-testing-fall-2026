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

    var data = {"OkPercent": 96.73957595856467, "KoPercent": 3.2604240414353316};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9545590043596527, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.9591263650546021, 500, 1500, "GET /posts/{id}/comments"], "isController": false}, {"data": [0.958923982425599, 500, 1500, "GET /posts"], "isController": false}, {"data": [0.9584208315833683, 500, 1500, "PUT /posts/{id}"], "isController": false}, {"data": [0.9564586357039188, 500, 1500, "POST /posts"], "isController": false}, {"data": [0.9579213128550389, 500, 1500, "GET /posts/{newId} (correlated)"], "isController": false}, {"data": [0.9568866943866944, 500, 1500, "GET /posts/{id}"], "isController": false}, {"data": [0.7346683354192741, 500, 1500, "POST /login"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 53674, 1750, 3.2604240414353316, 154.0389574095459, 0, 5002, 187.5, 397.0, 477.0, 5001.0, 242.6590593649832, 1703.2811283220724, 43.74008033498198], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /posts/{id}/comments", 9615, 294, 3.0577223088923557, 150.99563182527334, 0, 5002, 60.0, 295.0, 379.0, 2076.520000000004, 43.997126344737964, 503.99161883914394, 7.072779723799631], "isController": false}, {"data": ["GET /posts", 12063, 361, 2.992622067479068, 145.43828235099093, 0, 5002, 48.0, 289.0, 371.0, 2465.760000000024, 55.01311138980732, 1164.1005069974917, 8.130094915060996], "isController": false}, {"data": ["PUT /posts/{id}", 2381, 76, 3.1919361612767743, 141.69550608987822, 0, 5002, 50.0, 294.0, 371.8000000000002, 2004.399999999995, 11.003586217095533, 3.616698568863687, 3.944512056690883], "isController": false}, {"data": ["POST /posts", 4823, 164, 3.4003732116939664, 148.657059921211, 0, 5002, 48.0, 291.60000000000036, 379.8000000000002, 2871.3600000000242, 22.00042878712544, 7.740873626683787, 7.785246430005063], "isController": false}, {"data": ["GET /posts/{newId} (correlated)", 4753, 176, 3.7029244687565748, 139.62002945508075, 0, 5002, 50.0, 293.0, 377.0, 2062.2200000000003, 21.83410125547231, 7.454496916731362, 3.3303577427108646], "isController": false}, {"data": ["GET /posts/{id}", 19240, 593, 3.082120582120582, 150.60873180873145, 0, 5002, 49.0, 291.0, 379.0, 2959.3600000000006, 87.83062020104265, 31.29722368761926, 13.36805278168339], "isController": false}, {"data": ["POST /login", 799, 86, 10.763454317897372, 558.1551939924906, 0, 5002, 16.0, 2606.0, 3462.0, 5001.0, 3.6125076861865666, 1.778101771892068, 0.6010264096805259], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 335, 19.142857142857142, 0.624138316503335], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 732, 41.82857142857143, 1.363788799046093], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 62, 3.5428571428571427, 0.11551216603942319], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 344, 19.65714285714286, 0.6409062115735737], "isController": false}, {"data": ["401/Unauthorized", 18, 1.0285714285714285, 0.0335357901404777], "isController": false}, {"data": ["404/Not Found", 33, 1.8857142857142857, 0.06148228192420911], "isController": false}, {"data": ["Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 226, 12.914285714285715, 0.42106047620822], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 53674, 1750, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 732, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 344, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 335, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 226, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 62], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /posts/{id}/comments", 9615, 294, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 133, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 59, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 57, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 33, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 12], "isController": false}, {"data": ["GET /posts", 12063, 361, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 168, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 66, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 65, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 47, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 15], "isController": false}, {"data": ["PUT /posts/{id}", 2381, 76, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 26, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 18, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 13, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 9, "401/Unauthorized", 7], "isController": false}, {"data": ["POST /posts", 4823, 164, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 60, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 38, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 27, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 21, "401/Unauthorized", 11], "isController": false}, {"data": ["GET /posts/{newId} (correlated)", 4753, 176, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 60, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 34, "404/Not Found", 33, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 26, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 16], "isController": false}, {"data": ["GET /posts/{id}", 19240, 593, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 268, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 118, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 107, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 84, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 16], "isController": false}, {"data": ["POST /login", 799, 86, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Broken pipe", 30, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer (connect failed)", 21, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset", 17, "Non HTTP response code: java.net.SocketTimeoutException/Non HTTP response message: Read timed out", 16, "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset by peer", 2], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
