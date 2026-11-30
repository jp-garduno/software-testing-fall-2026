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

    var data = {"OkPercent": 97.40791268758527, "KoPercent": 2.592087312414734};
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
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9740791268758526, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.9393605292171996, 500, 1500, "GET /tasks"], "isController": false}, {"data": [0.9976608187134502, 500, 1500, "PATCH /tasks/id"], "isController": false}, {"data": [1.0, 500, 1500, "GET /health"], "isController": false}]}, function(index, item){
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
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 2199, 57, 2.592087312414734, 58.41018644838562, 9, 1587, 20.0, 39.0, 60.0, 1446.0, 35.27090751611972, 762.912284619302, 5.907775508853816], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["GET /tasks", 907, 55, 6.063947078280044, 111.84343991179712, 18, 1587, 24.0, 61.200000000000045, 1333.7999999999997, 1487.5199999999998, 14.547845892278573, 758.8605354844337, 2.2162733976518143], "isController": false}, {"data": ["PATCH /tasks/id", 855, 2, 0.23391812865497075, 20.566081871345016, 9, 621, 14.0, 26.0, 32.19999999999993, 73.03999999999905, 14.401940471979383, 2.465134776054037, 2.748149882299931], "isController": false}, {"data": ["GET /health", 437, 0, 0.0, 21.55148741418764, 11, 369, 15.0, 26.0, 34.099999999999966, 311.30000000000007, 7.443619268242829, 1.8100207009692035, 1.141258032338012], "isController": false}]}, function(index, item){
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
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,475 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,374 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,372 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,473 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,478 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,471 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,571 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 634 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 517 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,470 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,503 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,508 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,371 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,375 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, 3.508771929824561, 0.09095043201455207], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,417 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,428 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,397 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,422 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,446 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,453 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,345 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,336 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,081 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,457 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,094 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,347 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,332 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,482 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,382 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,468 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 946 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,360 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, 3.508771929824561, 0.09095043201455207], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,387 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,587 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 942 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 621 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,516 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,514 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,488 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,432 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,434 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, 3.508771929824561, 0.09095043201455207], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,416 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,537 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,210 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,427 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,533 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 568 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,454 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,450 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,340 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,230 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,335 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,128 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}, {"data": ["La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,449 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, 1.7543859649122806, 0.04547521600727603], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 2199, 57, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,375 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,360 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,434 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,475 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,374 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": ["GET /tasks", 907, 55, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,375 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,360 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,434 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,475 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 1,374 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1], "isController": false}, {"data": ["PATCH /tasks/id", 855, 2, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 568 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, "La operaci&oacute;n dur&oacute; demasiado: tard&oacute; 621 milisegundos, cuando no deber&iacute;a haber tardado m&aacute;s de 500 milisegundos.", 1, "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
