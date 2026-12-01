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

  var data = { OkPercent: 99.51122258666152, KoPercent: 0.48877741333847835 };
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
        data: [0.9889060389735674, 500, 1500, "Total"],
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
          data: [
            0.999222092570984,
            500,
            1500,
            "SPIKE - GET /posts/{id}/comments",
          ],
          isController: false,
        },
        { data: [1.0, 500, 1500, "BASE - POST /posts"], isController: false },
        {
          data: [1.0, 500, 1500, "SPIKE - PUT /posts/{id}"],
          isController: false,
        },
        {
          data: [0.9998853211009174, 500, 1500, "SPIKE - GET /posts/{id}"],
          isController: false,
        },
        {
          data: [0.9985104270109235, 500, 1500, "BASE - GET /posts/{id}"],
          isController: false,
        },
        {
          data: [0.9628796400449944, 500, 1500, "SPIKE - GET /posts"],
          isController: false,
        },
        {
          data: [0.9975393700787402, 500, 1500, "BASE - GET /posts"],
          isController: false,
        },
        {
          data: [1.0, 500, 1500, "BASE - PUT /posts/{id}"],
          isController: false,
        },
        {
          data: [
            0.9983221476510067,
            500,
            1500,
            "BASE - GET /posts/{id}/comments",
          ],
          isController: false,
        },
        { data: [1.0, 500, 1500, "SPIKE - POST /posts"], isController: false },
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
          15549,
          76,
          0.48877741333847835,
          96.2223294102508,
          44,
          4418,
          61.0,
          93.0,
          152.0,
          1039.0,
          37.03853684797264,
          135.73427834076932,
          8.66590758588491,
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
            "SPIKE - GET /posts/{id}/comments",
            2571,
            0,
            0.0,
            63.700894593543374,
            46,
            1024,
            58.0,
            69.0,
            81.0,
            179.5600000000004,
            47.83433802187989,
            81.22620550997247,
            10.55288176420518,
          ],
          isController: false,
        },
        {
          data: [
            "BASE - POST /posts",
            197,
            0,
            0.0,
            100.70050761421321,
            83,
            313,
            91.0,
            153.20000000000002,
            183.1,
            256.1600000000006,
            0.4839854853489977,
            0.6285179925289347,
            0.20063056306920501,
          ],
          isController: false,
        },
        {
          data: [
            "SPIKE - PUT /posts/{id}",
            420,
            0,
            0.0,
            111.44761904761906,
            85,
            401,
            95.0,
            159.0,
            163.95,
            211.23000000000076,
            8.00015238385493,
            9.565490979590088,
            3.574919284176841,
          ],
          isController: false,
        },
        {
          data: [
            "SPIKE - GET /posts/{id}",
            4360,
            0,
            0.0,
            60.2360091743119,
            44,
            702,
            56.0,
            66.0,
            73.94999999999982,
            161.39000000000033,
            80.37310819031467,
            97.3804390968625,
            17.025459069165116,
          ],
          isController: false,
        },
        {
          data: [
            "BASE - GET /posts/{id}",
            1007,
            0,
            0.0,
            67.37835153922536,
            48,
            768,
            57.0,
            72.20000000000005,
            155.0,
            183.91999999999996,
            2.4300720816813106,
            2.945007892606258,
            0.5147519944931236,
          ],
          isController: false,
        },
        {
          data: [
            "SPIKE - GET /posts",
            4445,
            76,
            1.7097862767154106,
            163.12575928009028,
            50,
            4418,
            64.0,
            85.0,
            735.0,
            3481.7199999999993,
            79.86990818105045,
            630.8644812779635,
            16.691562842524213,
          ],
          isController: false,
        },
        {
          data: [
            "BASE - GET /posts",
            1016,
            0,
            0.0,
            72.30019685039362,
            49,
            1161,
            57.0,
            101.10000000000048,
            160.0,
            188.66000000000008,
            2.424103606569893,
            19.147262262331672,
            0.5065997771542551,
          ],
          isController: false,
        },
        {
          data: [
            "BASE - PUT /posts/{id}",
            98,
            0,
            0.0,
            147.29591836734693,
            87,
            338,
            155.0,
            188.60000000000005,
            207.44999999999987,
            338.0,
            0.24596603158906608,
            0.29397931077431616,
            0.10987979508268726,
          ],
          isController: false,
        },
        {
          data: [
            "BASE - GET /posts/{id}/comments",
            596,
            0,
            0.0,
            70.96644295302019,
            49,
            794,
            60.0,
            79.0,
            154.14999999999998,
            191.08999999999992,
            1.45737306060569,
            2.4786355237740096,
            0.3215154517306305,
          ],
          isController: false,
        },
        {
          data: [
            "SPIKE - POST /posts",
            839,
            0,
            0.0,
            95.32657926102515,
            78,
            386,
            91.0,
            101.0,
            113.0,
            218.40000000000055,
            16.038691670967864,
            20.83633894520273,
            6.653341911834987,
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
            "The operation lasted too long: It took 3,300 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,690 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,880 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,556 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,744 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,914 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,689 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,568 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,933 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,044 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,248 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,727 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,418 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,657 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            2.6315789473684212,
            0.012862563508907325,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,917 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,344 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,686 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,569 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            2.6315789473684212,
            0.012862563508907325,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,279 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,584 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,246 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,261 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,219 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,663 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,669 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,301 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            2.6315789473684212,
            0.012862563508907325,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,075 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,282 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,260 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,583 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,472 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,704 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,017 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,313 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,673 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,923 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,244 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,437 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,247 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,266 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,910 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,678 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            2.6315789473684212,
            0.012862563508907325,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 2,996 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,280 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,687 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,922 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,877 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,202 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,725 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,237 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,239 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,552 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            2.6315789473684212,
            0.012862563508907325,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,509 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,700 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,688 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,225 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,253 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,406 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,777 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,226 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,701 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,420 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,577 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,576 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,565 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,655 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,306 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 4,359 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,317 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
          ],
          isController: false,
        },
        {
          data: [
            "The operation lasted too long: It took 3,490 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            1,
            1.3157894736842106,
            0.006431281754453662,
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
          15549,
          76,
          "The operation lasted too long: It took 3,657 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          2,
          "The operation lasted too long: It took 3,569 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          2,
          "The operation lasted too long: It took 3,301 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          2,
          "The operation lasted too long: It took 3,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          2,
          "The operation lasted too long: It took 3,552 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
          2,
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
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
        { data: [], isController: false },
        {
          data: [
            "SPIKE - GET /posts",
            4445,
            76,
            "The operation lasted too long: It took 3,657 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            "The operation lasted too long: It took 3,569 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            "The operation lasted too long: It took 3,301 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            "The operation lasted too long: It took 3,345 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
            "The operation lasted too long: It took 3,552 milliseconds, but should not have lasted longer than 1,500 milliseconds.",
            2,
          ],
          isController: false,
        },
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
