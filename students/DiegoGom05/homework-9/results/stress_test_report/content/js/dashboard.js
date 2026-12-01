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

  var data = { OkPercent: 90.46577400680543, KoPercent: 9.534225993194573 };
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
        data: [0.8895554377126695, 500, 1500, "Total"],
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
          data: [0.9972592433361995, 500, 1500, "GET /posts/{id}/comments"],
          isController: false,
        },
        {
          data: [0.687936507936508, 500, 1500, "GET /posts"],
          isController: false,
        },
        {
          data: [0.9977360931435963, 500, 1500, "PUT /posts/{id}"],
          isController: false,
        },
        {
          data: [0.9970854922279793, 500, 1500, "POST /posts"],
          isController: false,
        },
        {
          data: [0.9970777135517019, 500, 1500, "GET /posts/{id}"],
          isController: false,
        },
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
          45258,
          4315,
          9.534225993194573,
          923.4962879490953,
          41,
          13791,
          123.0,
          8260.0,
          10235.0,
          10356.990000000002,
          98.67074215624503,
          359.6342012427863,
          23.122787113807753,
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
            9304,
            2,
            0.021496130696474634,
            83.58039552880443,
            42,
            1685,
            63.0,
            134.0,
            184.0,
            363.70000000000437,
            20.59172435772588,
            35.02369718930377,
            4.543030425993511,
          ],
          isController: false,
        },
        {
          data: [
            "GET /posts",
            15750,
            4299,
            27.295238095238094,
            2482.4999365079307,
            139,
            13791,
            281.0,
            10224.0,
            10258.0,
            10392.0,
            34.337889189996446,
            271.1244893090617,
            7.167881074263589,
          ],
          isController: false,
        },
        {
          data: [
            "PUT /posts/{id}",
            1546,
            0,
            0.0,
            132.2263906856403,
            80,
            1133,
            106.5,
            181.0,
            228.29999999999973,
            444.0,
            3.4344870484738084,
            4.117130573266095,
            1.5349347911205404,
          ],
          isController: false,
        },
        {
          data: [
            "POST /posts",
            3088,
            0,
            0.0,
            116.73737046632107,
            78,
            888,
            97.0,
            160.0999999999999,
            219.09999999999945,
            425.4400000000005,
            6.8565236892005315,
            8.911738320540262,
            2.833732093354634,
          ],
          isController: false,
        },
        {
          data: [
            "GET /posts/{id}",
            15570,
            14,
            0.0899165061014772,
            86.94168272318552,
            41,
            10381,
            60.0,
            124.0,
            173.0,
            342.28999999999905,
            34.35288822404173,
            41.71248508299741,
            7.277179730196343,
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
      items: [
        {
          data: [
            "The operation lasted too long: It took 10,268 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,295 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,249 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,535 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,486 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,166 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,460 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,215 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,146 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,173 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,502 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,234 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            24,
            0.5561993047508691,
            0.05302929868752486,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,262 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            13,
            0.30127462340672073,
            0.02872420345574263,
          ],
          isController: false,
        },
        {
          data: [
            "Non HTTP response code: java.net.SocketException/Non HTTP response message: Connection reset",
            18,
            0.4171494785631518,
            0.03977197401564364,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,414 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,554 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,261 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,569 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,697 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,439 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 11,287 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,372 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,485 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,399 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,287 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,257 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,636 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,155 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,179 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,317 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,244 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,480 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,719 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,383 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,576 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,174 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,223 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,946 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,495 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,271 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,424 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,476 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,233 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,285 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,327 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,648 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,456 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,628 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,308 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,296 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,340 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,627 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,303 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,316 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,206 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,164 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,500 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,548 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,382 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,206 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            34,
            0.7879490150637312,
            0.07512483980732688,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,355 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,259 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,272 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,243 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,511 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,243 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            23,
            0.5330243337195828,
            0.050819744575544654,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,318 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,189 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,234 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,534 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,461 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,398 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,270 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,573 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,414 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,199 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,312 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,356 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,336 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,568 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,406 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,424 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,617 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,204 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,215 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,791 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,235 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,276 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,557 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,249 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            19,
            0.440324449594438,
            0.041981528127623846,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,165 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,359 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,174 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,309 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,259 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            18,
            0.4171494785631518,
            0.03977197401564364,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,337 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,477 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,607 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,242 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,400 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,710 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,215 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            31,
            0.7184241019698725,
            0.06849617747138627,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,262 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,938 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,318 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,184 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,369 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,261 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,434 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,336 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,303 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,320 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,365 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,457 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,392 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,290 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,560 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            32,
            0.7415990730011588,
            0.07070573158336647,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,251 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,191 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,052 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,470 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,457 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,484 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,438 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,776 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,442 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,243 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,297 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,328 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,183 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,200 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            20,
            0.46349942062572425,
            0.044191082239604045,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,238 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,379 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,244 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            22,
            0.5098493626882966,
            0.048610190463564455,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,269 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,558 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,271 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,308 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,354 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,277 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            11,
            0.2549246813441483,
            0.024305095231782228,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,462 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,155 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,200 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,233 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,302 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,277 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,470 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,545 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,163 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,655 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,321 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,290 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,194 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,169 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,272 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,586 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,328 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,233 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,206 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,526 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,184 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,155 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,220 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,598 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,510 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,379 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,156 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,170 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,278 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            11,
            0.2549246813441483,
            0.024305095231782228,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,183 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,206 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,368 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,254 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,291 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,449 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,327 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,164 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,530 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,285 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,308 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,382 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,258 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,637 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,165 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,183 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,509 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,761 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,468 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,406 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,555 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,713 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,277 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,433 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,480 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,175 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,432 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,651 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,155 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,310 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,296 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,276 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,502 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,229 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,263 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,518 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,460 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,503 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,434 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,156 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,311 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,184 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            8,
            0.1853997682502897,
            0.01767643289584162,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,197 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 11,297 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,347 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,399 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,239 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,257 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,287 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,467 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,518 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,732 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,290 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,627 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,531 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,517 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,224 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,682 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,373 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,392 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,268 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,263 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,693 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,185 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,326 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,501 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,553 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,341 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,481 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,224 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,182 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,354 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,271 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,211 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,340 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,610 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,384 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,749 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,404 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,448 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,462 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,501 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,235 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            24,
            0.5561993047508691,
            0.05302929868752486,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,549 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,234 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,203 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,453 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,220 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            37,
            0.8574739281575898,
            0.08175350214326749,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,247 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,262 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,242 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            27,
            0.6257242178447276,
            0.05965796102346547,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,194 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,698 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,352 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,683 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,286 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,160 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,179 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,461 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,460 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,706 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,281 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,312 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,249 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,356 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,534 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,270 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,505 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,231 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,383 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,234 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            40,
            0.9269988412514485,
            0.08838216447920809,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,562 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,466 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,811 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,734 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,524 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,433 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,304 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,568 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,896 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,626 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,192 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,477 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,606 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,332 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,247 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,735 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,418 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,224 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,335 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,506 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,469 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,264 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,752 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,596 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,263 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,195 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,453 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,617 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,230 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,190 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,301 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,174 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,192 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,466 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,239 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,173 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            11,
            0.2549246813441483,
            0.024305095231782228,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,197 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,416 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,180 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,282 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,519 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,994 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,294 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,241 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,537 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            40,
            0.9269988412514485,
            0.08838216447920809,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,767 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,384 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,163 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,556 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,324 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,184 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,223 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,472 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,151 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,524 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,303 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,491 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,525 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,245 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            17,
            0.3939745075318656,
            0.03756241990366344,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,555 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,270 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,320 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,189 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,752 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,556 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,305 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,224 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,307 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,182 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,188 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,559 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,393 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,261 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,235 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,366 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,252 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,276 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,640 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,232 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,386 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,329 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,516 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,507 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,351 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,344 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,299 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,397 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,416 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            37,
            0.8574739281575898,
            0.08175350214326749,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,519 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,806 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,320 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,232 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,172 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,339 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,167 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,631 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,468 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,297 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,326 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            39,
            0.9038238702201622,
            0.0861726103672279,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,581 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,767 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,276 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,329 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,441 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,157 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,306 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,218 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,913 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,372 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,347 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,181 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,178 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,318 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,387 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,200 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,208 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,330 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,637 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,199 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,295 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,251 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            20,
            0.46349942062572425,
            0.044191082239604045,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,747 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,489 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,238 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,163 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,628 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,501 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,492 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,510 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 7,338 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,614 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,945 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,418 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,258 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,211 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            38,
            0.880648899188876,
            0.08396305625524769,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,266 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,495 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,196 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,166 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,385 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,580 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,211 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,244 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,293 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,161 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,783 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,203 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,479 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,236 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,224 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            32,
            0.7415990730011588,
            0.07070573158336647,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,422 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,049 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,372 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,186 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,796 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,577 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,250 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,274 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,506 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,284 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,516 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,236 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,470 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,243 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,422 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,846 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,153 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,667 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,247 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            14,
            0.32444959443800697,
            0.030933757567722833,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,892 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,734 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,541 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,176 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,261 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            20,
            0.46349942062572425,
            0.044191082239604045,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,197 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            16,
            0.3707995365005794,
            0.03535286579168324,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,731 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,368 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,280 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,195 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,316 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,520 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,349 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,353 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,447 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,201 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            16,
            0.3707995365005794,
            0.03535286579168324,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,268 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,259 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,572 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,230 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            26,
            0.6025492468134415,
            0.05744840691148526,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,487 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,176 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,340 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,289 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,364 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,199 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            21,
            0.48667439165701043,
            0.04640063635158425,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,145 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,401 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,399 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,228 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,636 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,322 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,186 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,349 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,195 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,358 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,228 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,515 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,232 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            28,
            0.6488991888760139,
            0.061867515135445666,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,594 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,265 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,437 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,268 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,485 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,395 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,514 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,245 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,190 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,390 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,289 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,766 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,420 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,582 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,188 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            22,
            0.5098493626882966,
            0.048610190463564455,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,239 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            28,
            0.6488991888760139,
            0.061867515135445666,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,222 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,171 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,297 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,168 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            8,
            0.1853997682502897,
            0.01767643289584162,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,265 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,316 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,387 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,221 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,567 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,201 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,330 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,280 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,429 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,387 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,316 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,343 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,191 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,171 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,484 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,222 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,351 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,440 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,266 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,395 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,791 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,777 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,308 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,194 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,451 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,437 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,337 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,816 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,174 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,339 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,372 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,670 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,286 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,242 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,159 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,609 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,535 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,506 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,543 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,165 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,194 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,337 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,165 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,201 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,295 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,218 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            35,
            0.8111239860950173,
            0.07733439391930709,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,389 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,573 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,168 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,499 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,289 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,159 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,422 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,414 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,508 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,163 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,483 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,551 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,380 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,231 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            24,
            0.5561993047508691,
            0.05302929868752486,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,314 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,292 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,539 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,347 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,334 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,197 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,246 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,782 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,196 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,545 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,176 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,348 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,980 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,418 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,455 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,151 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,731 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,315 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,629 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,352 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            28,
            0.6488991888760139,
            0.061867515135445666,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,264 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,162 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,462 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,293 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,168 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,491 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,191 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,497 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,489 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,412 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,230 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,203 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            18,
            0.4171494785631518,
            0.03977197401564364,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,570 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,358 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,149 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,300 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,473 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,170 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,342 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,305 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,390 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,720 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,324 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,498 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,180 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,349 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            8,
            0.1853997682502897,
            0.01767643289584162,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,254 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,241 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,521 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,274 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,529 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,408 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,325 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,445 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,370 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,171 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,338 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,858 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,217 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,250 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,228 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            28,
            0.6488991888760139,
            0.061867515135445666,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,377 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,265 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            11,
            0.2549246813441483,
            0.024305095231782228,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,474 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,547 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,472 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,169 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,362 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,161 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,329 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,195 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,293 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,250 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            17,
            0.3939745075318656,
            0.03756241990366344,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,409 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,564 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,593 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,182 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,162 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,444 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,188 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,204 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,151 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,497 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,284 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,157 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,376 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,256 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            19,
            0.440324449594438,
            0.041981528127623846,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            27,
            0.6257242178447276,
            0.05965796102346547,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            43,
            0.996523754345307,
            0.0950108268151487,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,527 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,218 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,417 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,538 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,828 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,232 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,505 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,371 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,592 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,585 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,875 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,278 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,245 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,361 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,167 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,380 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,315 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,236 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,343 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            33,
            0.764774044032445,
            0.07291528569534668,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,522 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,508 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,492 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,191 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,607 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,760 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,231 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,539 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,275 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,221 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,582 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,420 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,613 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,306 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,161 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,178 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,190 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,479 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,657 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,934 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,536 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,247 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,222 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            35,
            0.8111239860950173,
            0.07733439391930709,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,299 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            11,
            0.2549246813441483,
            0.024305095231782228,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,365 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,685 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,523 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,196 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,255 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,473 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,208 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,180 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,222 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,418 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,758 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,255 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,203 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,299 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,357 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,172 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,185 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,324 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,376 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 9,343 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,486 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,342 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,370 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,257 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,254 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,718 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,421 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            41,
            0.9501738122827347,
            0.0905917185911883,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,241 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,304 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,351 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,509 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,187 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,337 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,273 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,309 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,575 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,348 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,310 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,159 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,220 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,663 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,499 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,160 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,323 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,229 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,362 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,169 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,507 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,708 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,523 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,314 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,490 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,440 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,187 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,351 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,190 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,621 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,496 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,054 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,299 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,245 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,415 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,411 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,634 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,403 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,197 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,469 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,298 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,162 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,531 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,285 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,481 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,230 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,550 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 9,315 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,482 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,305 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,178 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,736 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,217 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,369 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,175 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,230 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,020 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,221 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            31,
            0.7184241019698725,
            0.06849617747138627,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,283 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,390 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,300 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,360 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,642 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,282 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,275 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,231 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,357 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,482 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,228 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,305 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,318 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,306 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 11,299 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,524 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,349 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,208 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            31,
            0.7184241019698725,
            0.06849617747138627,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,769 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,454 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,447 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,416 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,178 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,498 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,384 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,158 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,192 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,305 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,614 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,228 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,923 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,268 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,385 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,495 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,427 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,186 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,504 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,255 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,518 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,164 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,236 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            22,
            0.5098493626882966,
            0.048610190463564455,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,750 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,263 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,740 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,548 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,333 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,161 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,203 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,498 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,185 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,409 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,257 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            14,
            0.32444959443800697,
            0.030933757567722833,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,218 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,284 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            53,
            1.2282734646581692,
            0.11710636793495073,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,269 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,497 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,264 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,361 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,367 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,157 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,182 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,483 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,334 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,205 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,292 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,167 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,021 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,552 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,229 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            36,
            0.8342989571263036,
            0.07954394803128728,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,284 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,378 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,444 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,916 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,256 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,403 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,179 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,670 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,820 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,170 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,326 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,411 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,648 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,499 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,519 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,218 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,455 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,176 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,316 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,484 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,244 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,148 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,481 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,109 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,338 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,243 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,593 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,059 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,317 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,285 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,194 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,304 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,852 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,248 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            16,
            0.3707995365005794,
            0.03535286579168324,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,363 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,599 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,275 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,531 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,269 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,360 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,298 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,179 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,193 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,186 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,233 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,394 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,369 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,328 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,201 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,410 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,599 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,325 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,281 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,171 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,520 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,204 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,425 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,323 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,162 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,223 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            39,
            0.9038238702201622,
            0.0861726103672279,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,961 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,292 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,375 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,546 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,286 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,375 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,169 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,154 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,505 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,170 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,333 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,292 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,757 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,327 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,153 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,509 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,344 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,603 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,160 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,839 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,371 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,206 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,553 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,902 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,217 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            29,
            0.6720741599073001,
            0.06407706924742587,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,291 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,254 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            22,
            0.5098493626882966,
            0.048610190463564455,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,307 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,446 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,381 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,750 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,291 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            8,
            0.1853997682502897,
            0.01767643289584162,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,248 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,640 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,911 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,302 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,434 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,242 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,528 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,286 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,431 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 9,348 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,444 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,521 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,132 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,759 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,283 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,204 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,488 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,168 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,195 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,289 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,304 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,587 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,552 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,423 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,165 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,294 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,540 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,222 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,584 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,188 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,273 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,413 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,271 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,238 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            23,
            0.5330243337195828,
            0.050819744575544654,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,216 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,360 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,185 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,547 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,233 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            36,
            0.8342989571263036,
            0.07954394803128728,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,319 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,185 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,630 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,191 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,177 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,236 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,147 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,310 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,174 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,346 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,459 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,818 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,208 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,223 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,592 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,256 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,442 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,271 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,544 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,180 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,275 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            12,
            0.27809965237543455,
            0.02651464934376243,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,200 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,352 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,166 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,321 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,306 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,473 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,270 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,428 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,501 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,639 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,189 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,359 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 9,141 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,231 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,566 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,321 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,208 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,307 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,338 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,288 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,373 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,256 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,158 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,518 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,350 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,415 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,325 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,189 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,172 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,158 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,283 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            9,
            0.2085747392815759,
            0.01988598700782182,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,450 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,215 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,507 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,616 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,302 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,200 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,173 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,645 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,338 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,613 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,166 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,331 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,267 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,524 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,246 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,550 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            46,
            1.0660486674391656,
            0.10163948915108931,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,381 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,204 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            23,
            0.5330243337195828,
            0.050819744575544654,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,167 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,252 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,423 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,167 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,450 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,240 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,300 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,459 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,173 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,329 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,412 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,957 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,294 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,533 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,287 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,241 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            33,
            0.764774044032445,
            0.07291528569534668,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,388 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,572 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,298 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,320 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,246 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            19,
            0.440324449594438,
            0.041981528127623846,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 13,761 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            19,
            0.440324449594438,
            0.041981528127623846,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            5,
            0.11587485515643106,
            0.011047770559901011,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,258 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,965 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,394 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,356 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,164 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,465 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,350 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,285 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,696 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,471 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,241 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,296 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,323 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,252 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,492 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,238 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,516 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,324 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,281 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,507 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,217 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,238 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,438 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,235 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,175 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,175 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,296 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,269 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            20,
            0.46349942062572425,
            0.044191082239604045,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            10,
            0.23174971031286212,
            0.022095541119802022,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            34,
            0.7879490150637312,
            0.07512483980732688,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,293 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,559 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,708 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,152 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,196 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,264 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,217 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,220 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,317 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            7,
            0.16222479721900349,
            0.015466878783861417,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,146 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,513 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,235 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,714 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,409 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,309 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,611 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,315 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,187 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,181 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            6,
            0.13904982618771727,
            0.013257324671881215,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,196 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,172 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            3,
            0.06952491309385864,
            0.006628662335940607,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,344 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 1,551 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,971 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,220 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,367 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,273 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,309 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,350 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,400 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,198 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            19,
            0.440324449594438,
            0.041981528127623846,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 8,315 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 10,488 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,229 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            4,
            0.09269988412514485,
            0.00883821644792081,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,809 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 5,181 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            0.046349942062572425,
            0.004419108223960405,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 6,187 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            0.023174971031286212,
            0.0022095541119802023,
          ],
          isController: false,
        },
      ],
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
        data: [
          "Total",
          45258,
          4315,
          "The operation lasted too long: It took 10,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          53,
          "The operation lasted too long: It took 10,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          46,
          "The operation lasted too long: It took 10,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          43,
          "The operation lasted too long: It took 10,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          41,
          "The operation lasted too long: It took 10,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          40,
        ],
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
        {
          data: [
            "GET /posts/{id}/comments",
            9304,
            2,
            "The operation lasted too long: It took 1,685 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            "The operation lasted too long: It took 1,508 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            "",
            "",
            "",
            "",
            "",
            "",
          ],
          isController: false,
        },
        {
          data: [
            "GET /posts",
            15750,
            4299,
            "The operation lasted too long: It took 10,213 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            53,
            "The operation lasted too long: It took 10,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            46,
            "The operation lasted too long: It took 10,212 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            43,
            "The operation lasted too long: It took 10,227 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            41,
            "The operation lasted too long: It took 10,214 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            40,
          ],
          isController: false,
        },
        { data: [], isController: false },
        { data: [], isController: false },
        {
          data: [
            "GET /posts/{id}",
            15570,
            14,
            "The operation lasted too long: It took 10,210 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            "The operation lasted too long: It took 10,199 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            "The operation lasted too long: It took 10,209 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            "The operation lasted too long: It took 10,207 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            "The operation lasted too long: It took 10,242 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
          ],
          isController: false,
        },
      ],
    },
    function (index, item) {
      return item;
    },
    [[0, 0]],
    0,
  );
});
