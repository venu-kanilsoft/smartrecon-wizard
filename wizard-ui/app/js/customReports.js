var app = angular.module('nextGen');
app.controller('reportsController', ['$scope', '$filter', '$route', '$location',
    '$window', '$timeout', '$rootScope', '$uibModal', 'ReconDetailsService',
    '$http', 'ColumnDataTypesSerice', 'ReconExecDetailsLogService',
    'ForceMatchService', 'ReconsService','SourceReferenceService','CustomReportService','ReconAssignmentService',
    function ($scope, $filter, $route, $location, $window, $timeout, $rootScope,
              $uibModal, ReconDetailsService, $http, ColumnDataTypesSerice,
              ReconExecDetailsLogService, ForceMatchService, ReconsService, SourceReferenceService,CustomReportService,ReconAssignmentService) {

        //List of sectioin available for each Source
        $scope.wizardReports= [
            {"wizardIdx": 1, "title": "Daily Settlement Summary Report", "template": "dailySettlementReport"}
        ]
        $scope.recon = {}
        // var columnDefs = [
        //     {headerName: 'ABC', field: 'aa'},
        //     {headerName: 'Name', field: 'N'},
        //     {headerName: 'Age', field: 'A'},
        //     {headerName: 'DOB', field: 'D'}
        // ]
        // var rowData = [
        //     {aa: 'aaaaa', N: 'sjal', A: '20', D: 'uiweriu'},
        //     {aa: 'bbbb', N: 'sldf', A: '20', D: 'uwiq'}
        // ]

        $scope.initGrid = function () {
            $scope.gridOptions = {
                columnDefs: [],
                rowData: null,
                enableSorting: true,
                checkboxSelection: true,
                enableColResize: true,
                suppressMenuHide: true,
                enableFilter: true,
                rowSelection: 'multiple',
                defaultColDef: {
                    width: 100,
                    filter: 'agTextColumFilter'

                }
                // onCellDoubleClicked: cellFocused
            };

        }

        $scope.currentTemp = $scope.wizardReports[0]
        $scope.wizards = "dailySettlementReport"
        $scope.nextWizard = function (stepIndex) {
            $scope.wizards = stepIndex
            stepIndex = $scope.currentTemp['wizardIdx'] + (stepIndex || 1)

            for (var i = 0; i < $scope.wizardReports.length; i++) {
                if (stepIndex == $scope.wizardTemplates[i]['wizardIdx']) {
                    $scope.currentTemp = $scope.wizardTemplates[i]
                }
            }
        }

        $scope.toEpoch = function (date) {
            return Math.round(new Date(date) / 1000.0);
        };

        // function cellFocused(data) {
        //     $scope.value = data.value;
        //     $scope.column = data.colDef.field;
        //     // $scope.type = $scope.columnDefs[$scope.column];
        // }


        $scope.initGrid()
        $scope.getRecons = function () {
            $scope.reconProcess = []
            $scope.reconNames = []
            $scope.report = []
            ReconAssignmentService.getAllRecons('dummy', {'userName': $rootScope.userData['userName']}, function (data) {
                console.log(data)
                angular.forEach(data.reconProcesses, function (v, k) {
                    $scope.reconProcess.push(v);

                })
                angular.forEach(data.reconNames, function (v, k) {
                    $scope.reconNames.push(v);

                });
            }, function (err) {
                $rootScope.showMsg(err.msg);

            });
        }

        $scope.generateDailySettlement = function () {
            var query = {}
            var statementDate = $scope.toEpoch($scope.statementDate)
            $scope.settelmentData = []
            query['statementDate'] = $filter('date')(statementDate * 1000, 'yyyy-MM-dd')
                query['reportType'] = 'daily_settlement_report'
            CustomReportService.getDailySettlementRpt('dummy', query, function (data) {

                if (!angular.isDefined(data) || data.length == 0 || angular.equals({}, data)) {
                    $rootScope.showMessage('No data found.','','warning')
                } else {
                    $scope.settelmentData = data
                }
            }, function (err) {
                $rootScope.showMessage(err.msg,'','error')
            });
        }


        $scope.outputwiseDataTransaction = function (recon, val) {
                $scope.showGrid = true;



            $scope.btnName=val
            var dataDict = {}
            dataDict['reconName'] = recon.reconName
            dataDict['uiParam'] = val

            CustomReportService.getOutputWiseData("dummy", dataDict,function (data) {
                $scope.resulDict = data;
                $scope.filepath=data['Path']
                $scope.rowData=data['Data']
                $scope.columnDefs = [{
                    'width': 30
                }]

                angular.forEach(data['columns'], function (k, v) {
                    $scope.columnDefs.push({
                        'field': k,
                        'editable': true
                    })
                })
                $scope.gridOptions.columnDefs = $scope.columnDefs;
                $scope.gridOptions.api.setColumnDefs($scope.gridOptions.columnDefs);
                $scope.gridOptions.rowData = $scope.rowData;
                $scope.gridOptions.api.setRowData($scope.gridOptions.rowData);




            }, function (err) {
                console.log(err)
            })
        }
        $scope.downloadGrid= function(){
            var path=window.location.origin +'/'+$scope.filepath
            $window.open(path)

        }
        $scope.directDownload=function(recon,k){
            var downloadParam = false
            var inputDict={'reconName':recon.reconName,'uiParam':k}
            CustomReportService.getOutputWiseData('dummy',inputDict,function (data) {
                var finalPath=data['Path']
                $window.open(window.location.origin +'/'+finalPath)
            })




        }

        $scope.getSummaryReport=function(reconName){
            $scope.Reporttable=true;
            CustomReportService.getSummaryData('dummy',{'reconName':reconName},function (data) {
                $scope.dbSummaryCol=data['0']
                $scope.misSummaryCol=data['1']
                console.log(data)

            })


        }

        //utility to export table data to excel
        $scope.exportToExcel = function (tableId, report_name, stmtDate) {
            var day = stmtDate.getDate();
            var month = stmtDate.getMonth() + 1;
            var year = stmtDate.getFullYear();
            var postfix = day + "_" + month + "_" + year;

            var tab_text = "<table border='3px'>";
            var textRange;
            var j = 0;
            tab = document.getElementById(tableId); // id of table

            for (j = 0; j < tab.rows.length; j++) {
                tab_text = tab_text + tab.rows[j].innerHTML + "</tr>";
                //tab_text=tab_text+"</tr>";
            }
            tab_text = tab_text + "</table>";
            tab_text = tab_text.replace(/<A[^>]*>|<\/A>/g, "");//remove if u want links in your table
            tab_text = tab_text.replace(/<img[^>]*>/gi, ""); // remove if u want images in your table
            tab_text = tab_text.replace(/<input[^>]*>|<\/input>/gi, ""); // remove input params

            var excelFile = "<html xmlns:o='urn:schemas-microsoft-com:office:office' xmlns:x='urn:schemas-microsoft-com:office:excel' xmlns='http://www.w3.org/TR/REC-html40'>";
            excelFile += "<head>";
            excelFile += "<!--[if gte mso 9]>";
            excelFile += "<xml>";
            excelFile += "<x:ExcelWorkbook>";
            excelFile += "<x:ExcelWorksheets>";
            excelFile += "<x:ExcelWorksheet>";
            excelFile += "<x:Name>";
            excelFile += "{worksheet}";
            excelFile += "</x:Name>";
            excelFile += "<x:WorksheetOptions>";
            excelFile += "<x:DisplayGridlines/>";
            excelFile += "</x:WorksheetOptions>";
            excelFile += "</x:ExcelWorksheet>";
            excelFile += "</x:ExcelWorksheets>";
            excelFile += "</x:ExcelWorkbook>";
            excelFile += "</xml>";
            excelFile += "<![endif]-->";
            excelFile += "</head>";
            excelFile += "<body>";
            excelFile += tab_text;
            excelFile += "</body>";
            excelFile += "</html>";

            //getting data from our div that contains the HTML table
            var data_type = 'data:application/vnd.ms-excel';
            a = document.createElement("a");
            a.download = report_name + '_' + postfix + '.xls';

            a.href = data_type + ', ' + encodeURIComponent(excelFile);
            document.body.appendChild(a);
            $timeout(function () {
                a.click();
                document.body.removeChild(a);
            })
        }
        $scope.getRecons()
    }])