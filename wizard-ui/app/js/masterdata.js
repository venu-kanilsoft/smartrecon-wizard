var app = angular.module('nextGen');
app.controller('masterdataController', ['$scope', '$route', '$location', '$timeout', '$uibModal', '$interval', "$window",
    '$rootScope', '$http', 'MasterDataServices', 'fileUploadService', 'ReconsService', 'SourceReferenceService',
    function ($scope, $route, $location, $timeout, $uibModal, $interval, $window, $rootScope, $http, MasterDataServices,
              fileUploadService, ReconsService, SourceReferenceService) {

        $scope.masterDataOptions = {};
        $scope.masterDataOptions.init = false;
        $scope.masterDataOptions.isLoading = true;
        $scope.masterDataOptions.isTableSorting = "name";
        $scope.masterDataOptions.sortField = "name";

        $scope.currentMaster = {};
        // To Be moved to the json file
        $scope.addEdit = false;
        $scope.loadTypes = ['CSV', 'Excel']
        $scope.newDeriveColumnType = ['SET NEW COLUMN', 'CONDITIONAL NEW COLUMN', 'LOGICAL FILTER', 'UPLOAD FILTER']
        $scope.dataTypes = ['np.int64', 'np.float64', 'np.datetime64', 'str', 'literal_eval']
        $scope.delimiter = ['|', ',']
        $scope.ruleFilters= {};
        $scope.groupbyFuncs = ['sum', 'avg', 'max', 'min', 'mean', 'size']
        $scope.dynamicForm = [];
        $scope.configurationSteps = ['defineSource', 'selectMatchColumns', 'defineSumColumns', 'resultsOfProcess'];
        $scope.active = {};

        $scope.masterData = [];

        $rootScope.flowelements = [];
        $rootScope.activeFlow = {};
        $scope.addMasterData = function() {
            $scope.currentMaster = {}; $scope.uploadSourceFileVar = false; $scope.editingSource = false;
            $scope.addEdit = !$scope.addEdit;
        }
        $scope.getMasterData = function() {
            $scope.masterDataOptions.searchFields = {};
            $scope.masterDataOptions.service = MasterDataServices;
            $scope.masterDataOptions.headers = [
                [
                    {
                        name: "Source Name",
                        searchable: true,
                        sortable: true,
                        dataField: "source",
                        colIndex: 0,
                    },
                    {
                        name: "Actions",
                        colIndex: 1,
                        actions: [{
                            toolTip: "Edit",
                            action: "setCurrentMaster",
                            posticon: "fa fa-edit fa-lg"
                        },
                        {
                            toolTip: "Delete",
                            action: "deleteSource",
                            posticon: "fa fa-trash fa-lg align-middle text-danger"
                        }]
                    }
                ]
            ];
            $scope.masterDataOptions.reQuery = true;
            /*$scope.masterDataOptions.reQuery = true;
            var query = {};
            $scope.feedDef = {}er
            MasterDataServices.get(undefined, {'query': query}, function (data) {
                    $scope.masterData = data.data;
                }, function (err) {
                    $rootScope.showMessage('Error', err.msg, 'error');
                }
            );*/
        }

        // Uploading source Defination file
        $scope.uploadSourceFileVar = false;
        $scope.uploadSourceFile = function (source) {
            $scope.sampleFile = true
            $scope.deleteModel = $uibModal.open({
                templateUrl: 'app/components/notifications/fileupload.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.title = "File Upload";
                    $scope.upload = function () {
                        var file = $scope.uploadFile;
                        var fileName = file.name;
                        var uploadUrl = '/api/utilities/dummy/upload';
                        $rootScope.openModalPopupOpen()
                        fileUploadService.uploadFileToUrl(file, uploadUrl, {masterDataName: $scope.source}).then(function (data) {
                            $scope.post = data.msg;
                            var structKey = $scope.secondStructure;

                            $scope.updateSourceDetails(data.msg, source, file)

                            $uibModalInstance.dismiss('cancel');
                        }).catch(function () {
                            $scope.error = 'unable to get posts';
                        });
                    }
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel');
                        $scope.sampleFile = false
                    };
                }
            });
        }
        // confirmation while uploading sample file to upload source Feed Details
        $scope.updateSourceDetails = function (id, source, file) {
            $scope.sampleFile = true
            $uibModal.open({
                templateUrl: 'app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, MasterDataServices) {
                    $scope.deleteMsg = "Do you want to update Source Details and Save?"
                    $scope.deleteTitle = "Source Details";

                    $scope.submit = function () {
                        $scope.saveDetails = true;

                        $uibModalInstance.dismiss('cancel');
                        var query = {}
                        query = {
                            'fileName': file.name,
                            'skipRows': 0,
                            'skipfooter': 0,
                            'saveSourceDetails': $scope.saveDetails,
                            'secondStructure': $scope.secondStructure
                        }
                        MasterDataServices.post({source: source, id: id}, function (data) {
                            query.master_id = data._id;
                            MasterDataServices.saveSourceDetails('dummy', query, function (data) {
                                $rootScope.openModalPopupClose(); $scope.getMasterData();
                                if (Object.keys(data).indexOf('sheetNames') != -1) {
                                    data['saveSourceDetails'] = $scope.saveDetails;
                                    $scope.selectSheets(source, data)
                                } else {
                                    $scope.updateDetails(data)
                                }
                                $scope.fileUploaded = true;
                                $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
                            });
                        });
                    }

                    $scope.cancel = function () {
                        $scope.saveDetails = false
                        var query = {}
                        query = {
                            'fileName': file.name,
                            'skipRows': 0,
                            'source': source,
                            'saveSourceDetails': $scope.saveDetails
                        }
                        MasterDataServices.saveSourceDetails('dummy', query, function (data) {
                            $rootScope.openModalPopupClose()
                            if (Object.keys(data).indexOf('sheetNames') != -1) {
                                data['saveSourceDetails'] = $scope.saveDetails
                                $scope.selectSheets(source, data)
                            }
                            else {
                                $scope.updateDetails(data)
                            }
                            $scope.fileUploaded = true;
                            $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');

                        });
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
        }
        $scope.viewProperties = function (sourceName) {
            $scope.hidePrev = false;
            var query = {
                'perColConditions': {
                    'source': sourceName
                }
            };
            $scope.feedDef = {}
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                    $scope.feedDef = data.data[0];
                    $scope.properties = true;
                    $scope.listSource = false;
                    $scope.showCustomFilterBox = false
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                }
            );
        }
        $scope.masterDataOptions.deleteSource = function (master) {
            $scope.currentMaster = master;
            $scope.source = master.source;
            $uibModal.open({
                templateUrl: '/app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, ReconsService) {
                    $scope.deleteTitle = $rootScope.resources.confirmation;
                    $scope.deleteMsg = $rootScope.resources['deleteMasterMsg'];
                    $scope.submit = function () {
                        $scope.feedDef = {'filters': []};
                        var index = $scope.sources.indexOf(master.source);
                        $scope.sources.splice(index, 1);
                        query = {};
                        query['master_id'] = master._id;
                        MasterDataServices.deleteSource('dummy', query, function (data) {
                            $uibModalInstance.dismiss('cancel');
                            $rootScope.showMessage('Delete', data, 'success');
                            $scope.getMasterData();
                        }, function (err) {
                            $rootScope.showMessage('Delete', err.msg, 'error');
                        });
                    };
                    $scope.cancel = function () {
                        $scope.refreshReconView()
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
        }

        $scope.masterDataOptions.setCurrentMaster = function(master) {
            $scope.currentMaster = master;
            $scope.addEdit = !$scope.addEdit;
            $scope.loadFile(master);
        }

        //Function load sample file in filter section
        $scope.loadFile = function (val) {
            this.source = val.source;
            $scope.closeData = false
            $scope.hidePrev = true;
            if (true) {
                var query = {
                    'source_id': val._id,
                    'saveSourceDetails': false
                }
                MasterDataServices.loadSampleFile('dummy', query, function (data) {
                    if (data['fileLoaded']) {
                        $scope.updateDetails(data)
                    }  else {
                        $scope.updateDetails(data)
                        $rootScope.showMessage('File', data.msg, 'error')
                    }
                }, function (err) {
                    $rootScope.showMessage('File', err.msg, 'error')
                })
            }
            else {
                $scope.updateDetails($scope.sampleData)
            }
        }

        // Function to update source data in to Grid
        $scope.updateDetails = function (data) {
            $scope.sampleData = data
            $scope.columnDefs = [{
                headerName: '',
                'width': 30,
                checkboxSelection: true,
                suppressAggregation: true,
                suppressSorting: true,
                suppressMenu: true,
                pinned: true
            }]
            $scope.defineSource = true;
            $scope.uploadSourceFileVar = true
            $scope.sourceDetails = data.sourceDetails;
            // $scope.expressions = data.filters
            $scope.derivedColumns = data.derivedColumns
            $scope.feedDetails = data.feedDetails
            angular.forEach(data.feedDetails, function (k, v) {
                if (k.dataType == 'str') {
                    $scope.columnDefs.push({
                        'field': k.fileColumn,
                        'filter': 'agTextColumnFilter',
                        'editable': true,
                        'filterParams': {'caseSensitive': true}
                    });
                }
                else if (k.dataType == 'np.int64' || k.dataType == 'np.float64') {
                    $scope.columnDefs.push({
                        'field': k.fileColumn,
                        'filter': 'agNumberColumnFilter',
                        'editable': true
                    });
                }
                else if (k.dataType == 'np.datetime64') {
                    $scope.columnDefs.push({
                        'field': k.fileColumn,
                        'filter': 'agDateColumnFilter',
                        'editable': true
                    });
                }
                else {
                    $scope.columnDefs.push({
                        'field': k.fileColumn,
                        'filter': 'agSetColumnFilter',
                        'editable': true
                    });
                }
            })
            $scope.gridOptions.columnDefs = $scope.columnDefs;
            // $scope.gridOptions.rowData = data.data;
            if (Object.keys(data).indexOf('data') != -1) {
                $scope.gridOptions.rowData = JSON.parse(data['data']);
                $scope.gridOptions.api.setRowData($scope.gridOptions.rowData);
            }
            $scope.gridOptions.api.setColumnDefs($scope.gridOptions.columnDefs);
        }

        function cellFocused(data) {
            $scope.value = data.value;
            $scope.column = data.colDef.field;
            // $scope.type = $scope.columnDefs[$scope.column];
        }

        $scope.$watch(window.getSelection(), function (oldValue, newValue) {
            $scope.selectedText = window.getSelection().toString()
        });

        function onCellClick() {
            console.log('cellClicked');
        }

        $scope.cellClick = 'cellClicked'


        function getText(data) {
            console.log(data);
            var text = "";
            if (window.getSelection) {
                text = window.getSelection().toString();
            } else if (document.selection && document.selection.type != "Control") {
                text = document.selection.createRange().text;
            }
            return text;
        }

        $scope.filterConditionsMasterArray = {
            'str': ['notEqual', 'equals', 'startWith', 'notStartWith', 'endsWith', 'contains', 'notContains', 'notEndsWith', 'isIn', 'notIsIn', 'subString'],
            'np.float64': ['>', '<', '>=', '<=', '!=', '==', '/', '-', '*'],
            'np.int64': ['>', '<', '>=', '<=', '!=', '==', '/', '-', '*'],
            'np.datetime64': ['changeFormat', 'formatToDate']
        }


        var stringExpressions = {
            'notEqual': "(df['$colName'].str.strip()!='$colValue')",
            'equals': "(df['$colName'].str.strip()=='$colValue')",
            'startWith': "(df['$colName'].str.strip().startswith('$colValue'))",
            'notStartWith': "(~df['$colName'].str.strip().str.startswith('$colValue'))",
            'endsWith': "(df['$colName'].str.strip().endswith('$colValue'))",
            'notEndsWith': "(~df['$colName'].str.strip().endswith('$colValue'))",
            'contains': "(df['$colName'].str.strip().str.contains('$colValue',case=False))",
            'notContains': "(~df['$colName'].str.strip().str.contains('$colValue'))",
            'isIn': "(df['$colName'].str.strip().isin('$colValue'))",
            'notIsIn': "(~df['$colName'].str.strip().isin('$colValue'))"
        }

        $scope.filters = [];
        $scope.customFilters = [];

        var numbericExpression = {
            'condition': "df['$colName'] $operator $colValue"
        };

        var dateExpression = {
            'formatToDate': "df['$colName']=pandas.to_datetime(df['$colName'],format='$colValue')",
            "changeFormat": "df['$colName']=df['$colName'].apply(lambda x: x.strftime('$colValue'))"
        }

        $scope.deleteFilter = function (index) {
            $scope.feedDef.filters.splice(index, 1)
            $scope.updateDerivedCols($scope.feedDef.filters)
        }

        $scope.saveSourceFilterCond = function(title, src) {
            angular.forEach($rootScope.flowelements, function (val, key) {
                if(val.title === title){
                    val['_filters'][src] = [];
                    if ($scope.filterCondExpArray.length > 0) {
                        $scope.customFilters.push($scope.buildCustomExpression())
                        $scope.filterCondExpArray = [{condValue: ''}]
                    }
                    angular.forEach($scope.customFilters, function (value, index) {
                        if ($scope.customFilters.indexOf(value) != -1) {
                            val['_filters'][src].push(value)
                        }
                    });
                }
            });
        }

        $scope.saveFilterCond = function () {
            var fil = [];
            if ($scope.filterCondExpArray.length > 0) {
                $scope.customFilters.push($scope.buildCustomExpression())
                $scope.filterCondExpArray = [{condValue: ''}]
            }
            angular.forEach($scope.customFilters, function (value, index) {
                if ($scope.customFilters.indexOf(value) != -1) {
                    fil.push(value)
                }
            });

            var query = {
                'reconName': $scope.recon.reconName,
                'reconProcess': $scope.recon.reconProcess,
                'source': $scope.source,
                'filters': fil
            }
            MasterDataServices.saveFilters('dummy', query, function (data) {
                console.log(data)
                $scope.updateFeedDefFilters()
                $scope.customFilters = []
            })
            $scope.showCustomFilterBox = false
            $scope.newcolumnName = ''
            $scope.valueOfColumn = ''
        }

        $scope.addFilterCond = function () {
            $scope.filterCondExpArray.push({condValue: ''})
            console.log($scope.filterCondExpArray)
        };

        $scope.reinitFilterParams = function () {
            $scope.newcolumnName = '';
            $scope.valueOfColumn = '';
            $scope.expressions = [];
            $scope.filterCondExpArray = [{condValue: ''}];
        }


        // $scope.addDeriveColumns = function () {
        //     $scope.newDerivedColumns = true
        //     $scope.addingColumn = {}
        // };

        $scope.setNewColumn = function () {
            var exp = "df['$colName'] = $colValue"
            if (Object.keys($scope.feedDef).indexOf('filters') == -1) {
                $scope.feedDef.filters = []
            }
            $scope.feedDef.filters.push(exp.replace('$colName', $scope.newcolumnName).replace('$colValue', $scope.valueOfColumn))
            if (Object.keys($scope.feedDef).indexOf('derivedColumns') == -1) {
                $scope.feedDef.derivedColumns = []
            }
            $scope.feedDef.derivedColumns.push($scope.newcolumnName)
            $scope.filterType = ''
            $scope.newcolumnName = ''
            $scope.valueOfColumn = ''
            $scope.updateSourceReference($scope.feedDef)
            $scope.showCustomFilterBox = !$scope.showCustomFilterBox
        }

        $scope.removeFilterCond = function (index) {
            $scope.filterCondExpArray.splice(index, 1)
            if ($scope.filterCondExpArray.length == 0) {
                $scope.showCustomFilterBox = false
            }
        }

        $scope.onChangeOfMdlField = function (val, index) {
            $scope.filterCondExpArray[index]['filterCondArray'] = $scope.filterConditionsMasterArray[val['selectedField']['dataType']]
            //$scope.filterCondArray = $scope.filterConditionsMasterArray[val['selectedField']['dataType']]
        }

        $scope.onChangeOfFilterCond = function (val) {
        }


        $scope.updateDerivedCols = function (filters) {
            if (filters != undefined & filters != []) {
                $scope.filterlength = filters.length
                if (!angular.isDefined(filters)) {
                    $scope.feedDef.derivedColumns = []
                }

                else {
                    $scope.feedDef.derivedColumns = []
                    for (var i = 0; i < filters.length; i++) {
                        var tmp = filters[i]
                        if (tmp.includes('=')) {
                            tmp = tmp.split('=')[0]
                            var tmp = tmp.replace(/(^.*\[|\].*$)/g, '').replace(/df|'|:/g, '').split(',');
                            angular.forEach(tmp, function (col, k) {
                                if (col.trim() != '') {
                                    if ($scope.feedDef.derivedColumns.indexOf(col) == -1) {
                                        $scope.feedDef.derivedColumns.push(col)
                                    }
                                    // if ($scope.fileColumns.indexOf(col) == -1) {
                                    //     $scope.fileColumns.push(col)
                                    // }
                                }
                            })
                        }
                    }
                }

            }
        }

        $scope.buildCustomExpression = function () {
            if ($scope.newcolumnName != undefined && $scope.newcolumnName != '') {
                var str = "df.loc["
            }
            else {
                var str = "df = df[";
            }

            for (i = 0; i < $scope.filterCondExpArray.length; i++) {

                if ($scope.filterCondExpArray[i]['selectedField']['dataType'] == 'str') {
                    str += buildCustomStringCondition($scope.filterCondExpArray[i])
                }
                else if ($scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.int64'
                    || $scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.float64') {
                    if (['/', '-', '+', '*'].indexOf($scope.filterCondExpArray[i]['selectedCond']) !== -1) {
                        str = ""
                        str += "df" + "['" + $scope.filterCondExpArray[i]['selectedField']['fileColumn'] + "'] = "
                        str += buildCustomNumericCondition($scope.filterCondExpArray[i])
                        return str
                    }
                    else {

                        str += buildCustomNumericCondition($scope.filterCondExpArray[i])
                    }
                }  else if ($scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.datetime64') {
                    str = ""

                    str += buildCustomDateCondition($scope.filterCondExpArray[i])
                    return str
                }

                // append logical operator if any
                if (angular.isDefined($scope.filterCondExpArray[i]['logicalOperator'])) {

                    if ($scope.filterCondExpArray[i]['logicalOperator'] != ''
                        && $scope.filterCondExpArray.length - 1 > i) {
                        str += ' ' + $scope.filterCondExpArray[i]['logicalOperator'] + ' '
                    }
                }
            }
            if ($scope.newcolumnName != undefined && $scope.newcolumnName != '') {
                str += ",'" + $scope.newcolumnName + "'" + "] = "
                str += $scope.valueOfColumn == undefined ? '' : $scope.valueOfColumn
            }
            else {
                str += "]"
            }
            return str;
        }

        function buildCustomDateCondition(value) {
            if (value['selectedCond'] == 'changeFormat') {
                return dateExpression[value['selectedCond']].replace('$colName',
                    value['selectedField']['fileColumn']).replace('$colValue',
                    value['condValue']).replace('$colName', value['selectedField']['fileColumn'])
            }
        }


        function buildCustomStringCondition(value) {

            if (value['selectedCond'] == 'isIn' || value['selectedCond'] == 'notIsIn') {
                var condValue = ''
                var condValue = '[' + value['condValue'].replace("^", "'").replace('$', "'").replace(/,/g, "','") + ']'
                return stringExpressions[value['selectedCond']].replace('$colName',
                    value['selectedField']['fileColumn']).replace('$colValue', condValue)
            } else {
                return stringExpressions[value['selectedCond']].replace('$colName',
                    value['selectedField']['fileColumn']).replace('$colValue', value['condValue'] == undefined ? '' : value['condValue'])
            }
        }

        function buildCustomNumericCondition(value) {
            return numbericExpression['condition'].replace('$colName',
                value['selectedField']['fileColumn']).replace('$operator', value['selectedCond']).replace('$colValue', value['condValue'])
        }


        $scope.buildExpression = function (value) {
            var str = "df = df["

            angular.forEach(value, function (v, k) {
                if (Object.keys(v).indexOf('operator') != -1) {
                    var exp = ''
                    var lenValue = Object.keys(v).length - 1
                    for (var i = 1; i <= lenValue; i++) {
                        exp += buildStringCondition(v['condition' + i], k);
                        if (v['operator'] == 'AND' && i < lenValue) {
                            exp += '&'
                        }
                        if (v['operator'] == 'OR' && i < lenValue) {
                            exp += '|'
                        }
                    }
                    str += exp
                }
                else {
                    str += buildStringCondition(v, k);
                }
            })
            str += "]"
            $scope.gridOptions.api.setFilterModel(null)
            $scope.gridOptions.api.onFilterChanged()
            return str;

        }

        function buildStringCondition(value, column) {
            return stringExpressions[value.type].replace('$colName', column).replace('$colValue', value.filter == undefined ? '' : value.filter);
        }
        $scope.getFields = function () {
            $scope.dynamicForm = [];
            ReconsService.getFields('dummy', {}, function (data) {
                $scope.dynamicForm = data;
            },function (err) {
              console.log(err)
            });

        }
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
                },
                onCellDoubleClicked: cellFocused,
            };
            $scope.getFields();
        }
        $scope.initProcess = function () {
            $scope.expressions = [];
            $scope.sourceDetails = []
            $scope.derivedColumns = []
            $scope.ruleDefined = []
            $scope.feedDef = {'filters': []}
            $scope.sources = []
            $scope.matchColumns = {}
            $scope.sumColumns = {}
            $scope.source = ''
            $scope.properties = false
            $scope.showCustomFilterBox = false
            $scope.active = {};
            $scope.listSource = false;
            $scope.reconEdit = false;
            $scope.showCustomFilterBox = false;
            $scope.recon = {}
            $scope.editingSource = false;
            $rootScope.flowelements = []
            $rootScope.activeFlow = {}
            $scope.getMasterData();
            $scope.initGrid();
        }

        $scope.buildDeriveColumns = function (columnName, selectedText) {
            $scope.selectedText = selectedText
            var filter = []
            var filter = $scope.gridOptions.api.getFilterModel()
            if (filter != undefined) {
                angular.forEach(filter, function (v, k) {
                    $scope.filterModule = buildStringCondition(v, k)
                    $scope.filterColumn = k
                })
            }
            var query = {}
            angular.forEach($scope.expressions, function (v, k) {
                $scope.filters.push(v)
            })

            query = {
                'completeValue': $scope.value,
                'selectedColumn': $scope.column,
                'columnType': $scope.type,
                'selectedText': $scope.selectedText,
                'reconName': $scope.recon.reconName,
                'reconProcess': $scope.recon.reconProcess,
                'source': $scope.source,
                'filters': $scope.feedDef.filters,
                'derivedColumns': $scope.derivedColumns,
                'filterModule': $scope.filterModule,
                'filterColumn': $scope.filterColumn,
                'columnName': columnName
            }
            // query['sourceDetails'] = $scope.sourceDetails
            MasterDataServices.deriveColumns('dummy', query, function (data) {
                if (data) {
                    $scope.columnDefs = [];
                    $scope.updateDetails(data);
                    $scope.updateFeedDefFilters()
                }
            })
            $scope.filterModule = '';
            $scope.filterColumn = '';
        }


        $scope.addDeriveColumn = function () {
            $scope.selectedText = window.getSelection().toString();
            $uibModal.open({
                templateUrl: 'addDeriveColumn.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'md',
                controller: function ($scope, $rootScope, $uibModalInstance, MasterDataServices) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }
                    $scope.getSourceDetails = function (columnName) {
                        var query = {
                            'perColConditions': {
                                'reconName': $scope.recon.reconName,
                                'reconProcess': $scope.recon.reconProcess,
                                'source': $scope.source
                            }
                        };
                        MasterDataServices.get(undefined, {'query': query}, function (data) {
                                $scope.feedDef = data.data[0];
                                $scope.buildDeriveColumns(columnName, $scope.selectedText)
                            }, function (err) {
                                $rootScope.showMessage('Save', err.msg, 'error');
                            }
                        );
                        $uibModalInstance.dismiss('cancel')
                    }
                }
            });
        }
        $scope.initProcess()
    }]);
