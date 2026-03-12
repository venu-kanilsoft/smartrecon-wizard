var app = angular.module('nextGen');
app.controller('sourcesController', ['$scope', '$route', '$location', '$timeout', '$uibModal', '$interval', "$window",
    '$rootScope', '$http', 'SourceDataService', 'fileUploadService', 'ReconsService', 'SourceReferenceService',
    function ($scope, $route, $location, $timeout, $uibModal, $interval, $window, $rootScope, $http, SourceDataService,
              fileUploadService, ReconsService, SourceReferenceService) {
        $scope.source = {};
        $scope.currentSource = {};
        // To Be moved to the json file
        $scope.sourceOptions = {};
        $scope.sourceOptions.init = false;
        $scope.sourceOptions.isLoading = true;
        $scope.sourceOptions.isTableSorting = "name";
        $scope.sourceOptions.sortField = "name";
        $scope.checked = false;
        $scope.row = 0;
        $scope.footer = 0;
        // $scope.parseData = [];
        $scope.parseData = [];

        $scope.properties = false;
        $scope.addSource = false;
        $scope.showCustomFilterBox = false;
        $scope.listSource = false;
        $scope.uploadSourceFileVar = false;
        $scope.editingSource = false;

        $scope.sourceTypes = [
            {
                name: 'URL', value: 'url', fields: [
                    {
                        type: 'select', 'key': 'outputType', name: 'Output Type', datas: [{value: 'xml', name: 'XML'},
                            {value: 'json', name: 'JSON'}], required: true, placeholder: 'Select output type'
                    }
                ]
            },
            {
                name: 'SFTP', value: 'sftp', fields: [
                    {
                        type: 'text',
                        'key': 'username',
                        'name': 'Username',
                        required: true,
                        placeholder: 'Enter username'
                    },
                    {
                        type: 'password',
                        'key': 'password',
                        'name': 'Password',
                        required: true,
                        placeholder: 'Enter password'
                    },
                    {type: 'text', 'key': 'ip', 'name': 'IP', required: true, placeholder: 'Enter IP'},
                    {type: 'number', 'key': 'port', 'name': 'Port', required: true, placeholder: 'Enter port'},
                ]
            },
            {
                name: 'Selenium Script', value: 'selenium', fields: [
                    {
                        type: 'text',
                        'key': 'scriptLocation',
                        'name': 'Location',
                        required: true,
                        placeholder: 'Enter Selenium Script location'
                    }
                ]
            },
            {
                name: 'Filesystem', value: 'filesystem', fields: [
                    {
                        type: 'text',
                        'key': 'filesystemLocation',
                        'name': 'Location',
                        required: true,
                        placeholder: 'Enter location'
                    }
                ]
            },
            {
                name: 'Input Sources', value: 'inputsources', fields: []
            },
            // {
            //     name: 'Email', value: 'email', fields: [
            //         {type: 'text', 'key': 'email', 'name': 'Email', required: true, placeholder: 'Enter Email'},
            //         {type: 'password', 'key': 'password', 'name': 'Password', required: true, placeholder: 'Enter Password'},
            //         {type: 'text', 'key': 'searchkey', 'name': 'Search Key', required: true, placeholder: 'Enter Search Key'},
            //         {type: 'text', 'key': 'searchvalue', 'name': 'Search Value', required: true, placeholder: 'Enter Search Value'},
            //         {type: 'text', 'key': 'path', 'name': 'Path', required: true, placeholder: 'Enter Path'},
            //     ]
            // },
            {
                name: 'Database', value: 'database', fields: [
                    {type: 'text', 'key': 'host', 'name': 'Host', required: true, placeholder: 'Enter host'},
                    {type: 'number', 'key': 'port', 'name': 'Port', required: true, placeholder: 'Enter port'},
                    {type: 'text', 'key': 'userName', 'name': 'UserName', required: true, placeholder: 'Enter User Name'},
                    {type: 'password', 'key': 'password', 'name': 'PassWord', required: true, placeholder: 'Enter Password'},
                    {type: 'text', 'key': 'dbName', 'name': 'DB Name', required: true, placeholder: 'Enter db name'},
                    {type: 'textarea', 'key': 'query', 'name': 'Query Name', required: true, placeholder: 'Enter query'}
                   
                ]
            },
            {
                name: 'API', value: 'api', fields: [
                    {
                        type: 'select', 'key': 'method', name: 'Method', datas: [{value: 'get', name: 'GET'},
                            {value: 'post', name: 'POST'},  {value: 'put', name: 'PUT'}], required: true, placeholder: 'Select method'
                    },
                    {type: 'text', 'key': 'apiUrl', 'name': 'URL', required: true, placeholder: 'Enter API url'},
                    {
                        type: 'textarea',
                        'key': 'headers',
                        'name': 'Headers',
                        required: true,
                        placeholder: 'Enter Headers'
                    },
                    {type: 'number', 'key': 'port', 'name': 'Port', required: true, placeholder: 'Enter port'},
                ]
            }
        ];
        $scope.addEdit = false;
        $scope.loadTypes = ['CSV', 'Excel', 'TLF01_02', 'TLF03_04', 'TLF05_06', 'TLF07_08', 'TLF11_12', 'TLF13_14'];
        $scope.newDeriveColumnType = ['SET NEW COLUMN', 'CONDITIONAL NEW COLUMN', 'LOGICAL FILTER', 'UPLOAD FILTER'];
        $scope.dataTypes = ['np.int64', 'np.float64', 'np.datetime64', 'str', 'literal_eval'];
        $scope.delimiter = ['|', ','];
        $scope.ruleFilters= {};
        $scope.groupbyFuncs = ['sum', 'avg', 'max', 'min', 'mean', 'size'];
        $scope.dynamicForm = [];
        $scope.configurationSteps = ['defineSource', 'selectMatchColumns', 'defineSumColumns', 'resultsOfProcess'];
        $scope.active = {};
        $scope.sourceTypeHash = {};
        $scope.sourceData = [];
        angular.forEach($scope.sourceTypes, function(a, b){
            $scope.sourceTypeHash[a.value] = a.fields;
        })
        $scope.valueChanged = function(){
            if($scope.checked == true){
                $scope.uploadSourceFilee();
               console.log("data");
            }else{
                console.log("no data");
            }
        }

        $scope.uploadSourceFilee = function (dropdowA) {
            $scope.sampleFile = true;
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
                        var uploadUrl = ($scope.source._id) ? '/api/utilities/'+$scope.source._id+'/upload' : '/api/utilities/dummy/upload';
                        $rootScope.openModalPopupOpen()
                        fileUploadService.uploadFileToUrl(file, uploadUrl, {structureFile: file.name}).then(function (data) {
                            $scope.source.structureid = data.msg;
                            $scope.source.structureFileName = fileName;
                            console.log(file);
                            /*var structKey = $scope.secondStructure
                            $scope.saveDetails = false;
                            var query = {}
                            query = {
                                'fileName': file.name,
                                'skipRows': 0,
                                'source': source,
                                'saveSourceDetails': $scope.saveDetails
                            }
                            SourceReferenceService.saveSourceDetails('dummy', query, function (data) {
                                $rootScope.openModalPopupClose()
                                $scope.fileUploaded = true;
                                $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
                            });*/
                            $rootScope.openModalPopupClose()
                            $scope.fileUploaded = true;
                                $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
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
        $scope.connect = function(){
            console.log("hak",$scope.source.host)
            var query = {}
            query = {
              'host': $scope.source.host,
              'port': $scope.source.port,
              'userName': $scope.source.userName,
              'password': $scope.source.password,
              'dbName': $scope.source.dbName,
              'query': $scope.source.query
            }
            MysqlConnectionService.connect('dummy', query, function(data){
                console.log(data);
                
            });
        }  

         $scope.saveSourceData = function(dropdowA,dropdowB) {
            $scope.source.loadType = $scope.dropdowA;
            $scope.source.delimeter = $scope.dropdowB;
            $scope.source.skipRow = $scope.row;
            $scope.source.skipFooter = $scope.footer;
            $scope.source.headerkey = $scope.source.headerkey;
            $scope.source.footerkey = $scope.source.footerkey;
            $scope.source.structureid =  $scope.source.structureid;
            $scope.source.structureFileName =  $scope.source.structureFileName;
            // $scope.source.parseIndex = $scope.parseData;
            $scope.source.fileName = $scope.source.fileName ? $scope.source.fileName : "";
            $scope.source.parseIndex = $scope.parseData;
            $scope.source.merge = $scope.source.merge;
            $scope.source.typeoftransaction = $scope.source.typeoftransaction;
            $scope.source.filetype = $scope.source.filetype;
            $scope.source.sheetno = $scope.source.sheetno;
            
            /*var sd = localStorage.getItem('sourceData');
            if (sd !== undefined && !(sd === null)) {
                var localData = JSON.parse(sd);
                localData.push($scope.source);
                localStorage.setItem('sourceData', JSON.stringify(localData));
                $scope.sourceData = localData;
            } else {
                var localData = [];
                localData.push($scope.source);
                localStorage.setItem('sourceData', JSON.stringify(localData));
                $scope.sourceData = localData;
            }
            $rootScope.showMessage('Success', 'Successfully added.', 'success');
            $scope.addSourceData();
            $scope.source = {};*/
            // {loadType: $scope.dropdowA, delimiter:$scope.dropdowB, FileId:$scope.source.id, StructureFileId:message, checkFlag:$scope:checked}
            $rootScope.openModalPopupOpen();
            if ($scope.source._id) {
                SourceDataService.put($scope.source._id, $scope.source, function (data) {
                    $rootScope.openModalPopupClose();
                    $scope.addSourceData();
                    $scope.source = {};
                    setTimeout(function () {
                        $scope.getSourceData();
                    }, 1000);
                });
            } else {
                SourceDataService.post($scope.source, function (data) {
                    $rootScope.openModalPopupClose();
                    $scope.addSourceData();
                    $scope.source = {};
                    setTimeout(function () { $scope.getSourceData();
                    }, 1000);
                });
            }
        }
        // $scope.parseAdd = function(presentparseindex){
        //     $scope.parseData.push(presentparseindex)
        //     $scope.presentparseindex = null
        // }
        $scope.parseAdd = function(presentparseindex){
            $scope.parseData.push(presentparseindex)
            $scope.presentparseindex = null
        }
        $scope.addSourceData = function() {
            if($scope.addEdit){
                $scope.source = {};
            }
            $scope.addEdit = !$scope.addEdit;
        }
        $scope.getSourceData = function() {

        $scope.sourceOptions.searchFields = {};
        $scope.sourceOptions.service = SourceDataService;
        $scope.sourceOptions.headers = [
            [
                {
                    name: "Source Name",
                    searchable: true,
                    sortable: true,
                    dataField: "name",
                    colIndex: 0,
                },
                {
                    name: "Actions",
                    colIndex: 1,
                    actions: [{
                        toolTip: "Edit",
                        action: "setCurrentSource",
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

        $scope.sourceOptions.reQuery = true;

            /*var query = {};
            SourceDataService.get(undefined, {'query': query}, function (data) {
                    $scope.sourceData = data.data;
                }, function (err) {
                    $rootScope.showMessage('Error', err.msg, 'error');
                }
            );*/
        }
        $scope.sourceOptions.setCurrentSource = function ( source ) {
            $scope.loadFile(source);
            console.log("source of the row", source)
            $scope.source = source;
            if (source.type === 'inputsources') {
                $scope.source = source;
                $scope.addSource = true;
                $scope.editingSource = true;
                $scope.addEdit = true;
                $scope.dropdowA = source.loadType;
                $scope.dropdowB = source.delimeter;
                $scope.parseData = source.parseIndex;
                $scope.row = source.skipRow;
                $scope.footer = source.skipFooter; 
            } else {
               $scope.addSourceData();
            }
        }
        $scope.getSourceRef = function (score) {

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
        $scope.getFields = function () {
            $scope.dynamicForm = [];
            ReconsService.getFields('dummy', {}, function (data) {
                $scope.dynamicForm = data;
            }, function (err) {
                console.log(err)
            });

        }
        $scope.sourceOptions.deleteSource = function (source) {
            $scope.currentSource = source;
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
                    $scope.deleteMsg = $rootScope.resources['deleteReconMsg'];
                    $scope.submit = function () {
                        /*localStorage.setItem('sourceData', JSON.stringify($scope.sourceData));
                        $uibModalInstance.dismiss('cancel');*/
                        SourceDataService.deleteData($scope.currentSource._id, function (data) {
                            $uibModalInstance.dismiss('cancel');
                            $rootScope.showMessage('Delete', data, 'success');
                            $scope.getSourceData();
                        }, function (err) {
                            $rootScope.showMessage('Delete', err.msg, 'error');
                        });
                    };
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
        }
        $scope.getSourceData();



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
        })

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

        // Uploading source Defination file
        $scope.uploadSourceFileVar = false;
        $scope.uploadSourceFile = function (source) {
            $scope.sampleFile = true;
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
                        var uploadUrl = ($scope.source._id) ? '/api/utilities/'+$scope.source._id+'/upload' : '/api/utilities/dummy/upload';
                        $rootScope.openModalPopupOpen()
                        fileUploadService.uploadFileToUrl(file, uploadUrl, {sourceName: source}).then(function (data) {
                            $scope.source.id = data.msg;
                            $scope.source.fileName = fileName;
                            console.log(data.msg);
                            /*var structKey = $scope.secondStructure
                            $scope.saveDetails = false;
                            var query = {}
                            query = {
                                'fileName': file.name,
                                'skipRows': 0,
                                'source': source,
                                'saveSourceDetails': $scope.saveDetails
                            }
                            SourceReferenceService.saveSourceDetails('dummy', query, function (data) {
                                $rootScope.openModalPopupClose()
                                $scope.fileUploaded = true;
                                $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
                            });*/
                            $rootScope.openModalPopupClose()
                            $scope.fileUploaded = true;
                            $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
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
        $scope.initGrid();

        $scope.viewProperties = function (sourceName) {
            $scope.matchCSources = []; $scope.matchC = {};
            angular.forEach($scope.sources, function(k, v){
                if (k !== sourceName) {
                    $scope.matchCSources.push(k);
                }
            });
            $scope.hidePrev = false;
            var query = {
                'perColConditions': {
                    'reconId': $scope.source._id,
                    'source': sourceName
                }
            };
            $scope.feedDef = {};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                    $scope.feedDef = data.data[0];
                    if (!data.data[0].matchCriteria) {
                        $scope.feedDef.matchCriteria = [];
                    }
                    $scope.feedDef['folderName'] = ($scope.feedDef['folderName']) ? $scope.feedDef['folderName'] : '';
                    $scope.properties = true;
                    $scope.listSource = false;
                    $scope.showCustomFilterBox = false;
                // } else {
                //     $scope.properties = true;
                // }
            }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                }
            );
        }
        //Function load sample file in filter section
        $scope.loadFile = function (source) {
            // $scope.closeData = false
            // $scope.hidePrev = true
            if (true) {
                var query = {
                    'sourceId': source._id, 
                    'saveSourceDetails': false,
                    'uploadsource' : true
                }
                SourceReferenceService.loadSampleFile('dummy', query, function (data) {
                    if (data['fileLoaded']) {
                        $scope.updateDetails(data)
                    } else {
                        $scope.updateDetails(data)
                        $rootScope.showMessage('File', data.msg, 'error')
                    }
                }, function (err) {
                    $rootScope.showMessage('File', err.msg, 'error')
                });
            } else {
                $scope.updateDetails($scope.sampleData)
            }
        }
        // $scope.initProcess();
        // $scope.initProcess = function () {
        //     $scope.properties = false;
        //     $scope.addSource = false;
        //     $scope.showCustomFilterBox = false;
        //     $scope.listSource = false;
        //     $scope.uploadSourceFileVar = false;
        //     $scope.editingSource = false;
        //     // $scope.initGrid()
        // }

    }]);
    