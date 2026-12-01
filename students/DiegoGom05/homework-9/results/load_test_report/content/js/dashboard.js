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
  var cell = document.createElement("th");
  cell.setAttribute("data-sorter", false);
  cell.colSpan = 1;
  cell.innerHTML = "Requests";
  newRow.appendChild(cell);

  cell = document.createElement("th");
  cell.setAttribute("data-sorter", false);
  cell.colSpan = 3;
  cell.innerHTML = "Executions";
  newRow.appendChild(cell);

  cell = document.createElement("th");
  cell.setAttribute("data-sorter", false);
  cell.colSpan = 7;
  cell.innerHTML = "Response Times (ms)";
  newRow.appendChild(cell);

  cell = document.createElement("th");
  cell.setAttribute("data-sorter", false);
  cell.colSpan = 1;
  cell.innerHTML = "Throughput";
  newRow.appendChild(cell);

  cell = document.createElement("th");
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
function createTable(
  table,
  info,
  formatter,
  defaultSorts,
  seriesIndex,
  headerCreator,
) {
  var tableRef = table[0];

  // Create header and populate it with data.titles array
  var header = tableRef.createTHead();

  // Call callback is available
  if (headerCreator) {
    headerCreator(header);
  }

  var newRow = header.insertRow(-1);
  for (var index = 0; index < info.titles.length; index++) {
    var cell = document.createElement("th");
    cell.innerHTML = info.titles[index];
    newRow.appendChild(cell);
  }

  var tBody;

  // Create overall body if defined
  if (info.overall) {
    tBody = document.createElement("tbody");
    tBody.className = "tablesorter-no-sort";
    tableRef.appendChild(tBody);
    var newRow = tBody.insertRow(-1);
    var data = info.overall.data;
    for (var index = 0; index < data.length; index++) {
      var cell = newRow.insertCell(-1);
      cell.innerHTML = formatter ? formatter(index, data[index]) : data[index];
    }
  }

  // Create regular body
  tBody = document.createElement("tbody");
  tableRef.appendChild(tBody);

  var regexp;
  if (seriesFilter) {
    regexp = new RegExp(seriesFilter, "i");
  }
  // Populate body with data.items array
  for (var index = 0; index < info.items.length; index++) {
    var item = info.items[index];
    if (
      (!regexp ||
        (filtersOnlySampleSeries && !info.supportsControllersDiscrimination) ||
        regexp.test(item.data[seriesIndex])) &&
      (!showControllersOnly ||
        !info.supportsControllersDiscrimination ||
        item.isController)
    ) {
      if (item.data.length > 0) {
        var newRow = tBody.insertRow(-1);
        for (var col = 0; col < item.data.length; col++) {
          var cell = newRow.insertCell(-1);
          cell.innerHTML = formatter
            ? formatter(col, item.data[col])
            : item.data[col];
        }
      }
    }
  }

  // Add support of columns sort
  table.tablesorter({ sortList: defaultSorts });
}

$(document).ready(function () {
  // Customize table sorter default options
  $.extend($.tablesorter.defaults, {
    theme: "blue",
    cssInfoBlock: "tablesorter-no-sort",
    widthFixed: true,
    widgets: ["zebra"],
  });

  var data = { OkPercent: 100.0, KoPercent: 0.0 };
  var dataset = [
    {
      label: "FAIL",
      data: data.KoPercent,
      color: "#FF6347",
    },
    {
      label: "PASS",
      data: data.OkPercent,
      color: "#9ACD32",
    },
  ];
  $.plot($("#flot-requests-summary"), dataset, {
    series: {
      pie: {
        show: true,
        radius: 1,
        label: {
          show: true,
          radius: 3 / 4,
          formatter: function (label, series) {
            return (
              '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">' +
              label +
              "<br/>" +
              Math.round10(series.percent, -2) +
              "%</div>"
            );
          },
          background: {
            opacity: 0.5,
            color: "#000",
          },
        },
      },
    },
    legend: {
      show: true,
    },
  });

  // Creates APDEX table
  createTable(
    $("#apdexTable"),
    {
      supportsControllersDiscrimination: true,
      overall: {
        data: [0.9999367728882145, 500, 1500, "Total"],
        isController: false,
      },
      titles: [
        "Apdex",
        "T (Toleration threshold)",
        "F (Frustration threshold)",
        "Label",
      ],
      items: [
        {
          data: [1.0, 500, 1500, "GET /posts/{id}/comments"],
          isController: false,
        },
        {
          data: [0.999819233550253, 500, 1500, "GET /posts"],
          isController: false,
        },
        { data: [1.0, 500, 1500, "PUT /posts/{id}"], isController: false },
        { data: [1.0, 500, 1500, "POST /posts"], isController: false },
        { data: [1.0, 500, 1500, "GET /posts/{id}"], isController: false },
      ],
    },
    function (index, item) {
      switch (index) {
        case 0:
          item = item.toFixed(3);
          break;
        case 1:
        case 2:
          item = formatDuration(item);
          break;
      }
      return item;
    },
    [[0, 0]],
    3,
  );

  // Create statistics table
  createTable(
    $("#statisticsTable"),
    {
      supportsControllersDiscrimination: true,
      overall: {
        data: [
          "Total",
          7908,
          0,
          0.0,
          72.64428426909464,
          48,
          690,
          59.0,
          139.10000000000036,
          159.0,
          186.0,
          21.98034332473539,
          80.33813650281702,
          5.144859774727886,
        ],
        isController: false,
      },
      titles: [
        "Label",
        "#Samples",
        "FAIL",
        "Error %",
        "Average",
        "Min",
        "Max",
        "Median",
        "90th pct",
        "95th pct",
        "99th pct",
        "Transactions/s",
        "Received",
        "Sent",
      ],
      items: [
        {
          data: [
            "GET /posts/{id}/comments",
            1614,
            0,
            0.0,
            70.84634448574968,
            49,
            301,
            60.0,
            107.0,
            157.0,
            170.8499999999999,
            4.590104258501931,
            7.799299606506629,
            1.0127504081040652,
          ],
          isController: false,
        },
        {
          data: [
            "GET /posts",
            2766,
            0,
            0.0,
            68.48590021691979,
            48,
            690,
            58.0,
            96.30000000000018,
            158.0,
            170.0,
            7.68824526780999,
            60.72590376751119,
            1.6067231321399784,
          ],
          isController: false,
        },
        {
          data: [
            "PUT /posts/{id}",
            266,
            0,
            0.0,
            142.15789473684208,
            86,
            317,
            156.0,
            168.0,
            234.19999999999936,
            277.5399999999994,
            0.7813394978865648,
            0.934438254352443,
            0.3485741885157781,
          ],
          isController: false,
        },
        {
          data: [
            "POST /posts",
            532,
            0,
            0.0,
            100.85714285714276,
            83,
            341,
            92.0,
            115.19999999999993,
            188.34999999999997,
            209.66999999999996,
            1.534220027915883,
            1.9902548549989043,
            0.6339618582663314,
          ],
          isController: false,
        },
        {
          data: [
            "GET /posts/{id}",
            2730,
            0,
            0.0,
            65.64945054945068,
            50,
            331,
            58.0,
            69.0,
            155.0,
            170.0,
            7.654949639965006,
            9.269175425403496,
            1.6216657244021848,
          ],
          isController: false,
        },
      ],
    },
    function (index, item) {
      switch (index) {
        // Errors pct
        case 3:
          item = item.toFixed(2) + "%";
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
    },
    [[0, 0]],
    0,
    summaryTableHeader,
  );

  // Create error table
  createTable(
    $("#errorsTable"),
    {
      supportsControllersDiscrimination: false,
      titles: [
        "Type of error",
        "Number of errors",
        "% in errors",
        "% in all samples",
      ],
      items: [],
    },
    function (index, item) {
      switch (index) {
        case 2:
        case 3:
          item = item.toFixed(2) + "%";
          break;
      }
      return item;
    },
    [[1, 1]],
  );

  // Create top5 errors by sampler
  createTable(
    $("#top5ErrorsBySamplerTable"),
    {
      supportsControllersDiscrimination: false,
      overall: {
        data: ["Total", 7908, 0, "", "", "", "", "", "", "", "", "", ""],
        isController: false,
      },
      titles: [
        "Sample",
        "#Samples",
        "#Errors",
        "Error",
        "#Errors",
        "Error",
        "#Errors",
        "Error",
        "#Errors",
        "Error",
        "#Errors",
        "Error",
        "#Errors",
      ],
      items: [
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
      ],
    },
    function (index, item) {
      return item;
    },
    [[0, 0]],
    0,
  );
});
