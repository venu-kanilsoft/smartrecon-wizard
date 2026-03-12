var app = angular.module('nextGen');
app.controller('configurationController', ['$scope', '$route', '$location', '$timeout', '$uibModal', '$interval', "$window",
    '$rootScope', '$http', 'ReconsService', 'fileUploadService', 'ReconProcessService', 'SourceReferenceService',
    'MatchRuleReferenceService', 'ReconDetailsService', 'FlowsService', 'MatchRuleSumColumnsService',
    'MasterDataServices', 'SourceDataService',
    function ($scope, $route, $location, $timeout, $uibModal, $interval, $window, $rootScope, $http, ReconsService,
              fileUploadService, ReconProcessService, SourceReferenceService, MatchRuleReferenceService,
              ReconDetailsService, FlowsService, MatchRuleSumColumnsService, MasterDataServices, SourceDataService) {

        // To Be moved to the json file
        $scope.loadTypes = ['CSV', 'Excel', 'SFMSMultiSheet', 'TLF01_02', 'TLF03_04', 'TLF05_06', 'TLF07_08', 'TLF11_12', 'TLF13_14']
        $scope.newDeriveColumnType = ['SET NEW COLUMN', 'CONDITIONAL NEW COLUMN', 'LOGICAL FILTER', 'UPLOAD FILTER']
        $scope.dataTypes = ['np.int64', 'np.float64', 'np.datetime64', 'str', 'literal_eval']
        $scope.delimiter = ['|', ',']
        $scope.ruleFilters = {};
        $scope.groupbyFuncs = ['sum', 'avg', 'max', 'min', 'mean', 'size']
        $scope.dynamicForm = [];
        $scope.displayColumns = { used: [], unused: [] };
        $scope.configurationSteps = ['defineSource', 'selectMatchColumns', 'defineSumColumns', 'resultsOfProcess'];
        $scope.active = {};
        $scope.source = {};
        $scope.check = false;
        $scope.users = [{}];
        $scope.isChecked = true;
        $scope.feed = [];
        $rootScope.flowelements = []
        $rootScope.activeFlow = {}

        // Limit items to be dropped in list1
        $scope.optionsList1 = {
            accept: function (dragEl) {
                if ($scope.list1.length >= 2) {
                    return false;
                } else {
                    return true;
                }
            }
        }
        $scope.checkAll = function(){
           angular.forEach($scope.feedDef.feedDetails,function(feed,indx){
               if(feed.required == true){
                   feed.required = false;
               }
               else if(feed.required == false){
                   feed.required = true
               }
           })
        }
        $scope.change = function(){
            $scope.check == true;
        }
        $scope.add = function (item) {
            if(!item.filter)
            item.filter = [];
        //    $scope.itemOne.filter.push({})
         item.filter.push('')
            console.log(item)
        }

        $scope.repeat = function() {
            $scope.users.push({});
            console.log($scope.users);
        }

        $scope.deleteMatchCriteria = function(matchC){
            $scope.users.filter(function(usr,indx){
                if(usr.$$hashKey == matchC.$$hashKey){
                 $scope.users.pop(usr)
                }
                console.log($scope.users,"userssss")
            })
        }
        $scope.initiVaiables = function () {
            $scope.filterCondExpArray = [{condValue: ''}]
            $scope.present = 'defineSource';
            $scope.next = 'selectMatchColumns';
            $scope.create = false;
            $scope.filterCondArray = []
            $scope.addSource = false;
        }
        $scope.getFields = function () {
            $scope.dynamicForm = [];
            ReconsService.getFields('dummy', {}, function (data) {
                $scope.dynamicForm = data;
            }, function (err) {
                console.log(err)
            });
        }
       
    //     $scope.fileLoad = function (val,sourceName) {
    //         if(val == 'FixedFormat' || val == 'HTML'){
    //             $scope.sampleFile = true;
    //             $scope.deleteModel = $uibModal.open({
    //                 templateUrl: 'app/components/notifications/fileupload.html',
    //                 windowClass: 'modal show modalDialogCenter',
    //                 backdrop: 'static',
    //                 backdropClass: 'show',
    //                 scope: $scope,
    //                 keyboard: false,
    //                 size: "md",
    //                 controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
    //                     $scope.title = "File Upload";
    //                     $scope.upload = function () {
    //                         var file = $scope.uploadFile;
    //                         var fileName = file.name;
    //                         var uploadUrl = ($scope.source._id) ? '/api/utilities/'+$scope.source._id+'/upload' : '/api/utilities/dummy/upload';
    //                         $rootScope.openModalPopupOpen()
    //                         // val = 'FixedFormat' ? vHead = "FixedFormat" : vHead = "HTML";
    //                         var vHead;
    //                         if(val == "FixedFormat" ){
    //                             vHead = 'FixedFormat';
    //                         }else{
    //                             vHead = 'HTML';
    //                         }
    //                         fileUploadService.uploadFileToUrl(file, uploadUrl, {[vHead]:$scope.sourceName}).then(function (data) { 
    //                             $scope.source.id = data.msg;
    //                             $scope.source.fileName = fileName;
    //                             /*var structKey = $scope.secondStructure
    //                             $scope.saveDetails = false;
    //                             var query = {}
    //                             query = {
    //                                 'fileName': file.name,
    //                                 'skipRows': 0,
    //                                 'source': source,
    //                                 'saveSourceDetails': $scope.saveDetails
    //                             }
    //                             SourceReferenceService.saveSourceDetails('dummy', query, function (data) {
    //                                 $rootScope.openModalPopupClose()
    //                                 $scope.fileUploaded = true;
    //                                 $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
    //                             });*/
    //                             $rootScope.openModalPopupClose()
    //                             $scope.fileUploaded = true;
    //                                 $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');
    //                             $uibModalInstance.dismiss('cancel');
    //                         }).catch(function () {
    //                             $scope.error = 'unable to get posts';
    //                         });
    //                     }
    //                     $scope.cancel = function () {
    //                         $uibModalInstance.dismiss('cancel');
    //                         $scope.sampleFile = false
    //                     };
    //                 }
    //             });  
    //     }
    // }

        $scope.initProcess = function () {
            $scope.filterConditions = [
                {key: 'contains', value: 'contains'},
                {key: 'startsWith', value: 'startsWith'},
                {key: 'endsWith', value: 'endsWith'},
                {key: 'equals', value: 'equals'},
                {key: 'notEqual', value: 'notEqual'},
                {key: 'notStartsWith', value: 'notStartsWith'},
                {key: 'notEndsWith', value: 'notEndsWith'},
                {key: 'notContains', value: 'notContains'}
            ]
            $scope.expressions = [];
            $scope.sourceDetails = []
            $scope.derivedColumns = []
            $scope.ruleDefined = []
            $scope.feedDef = {'filters': [], matchCriteria: []}
            $scope.itemOne = {'filter': []}
            $scope.sources = [];
            $scope.selfMatchSource = undefined;
            $scope.matchColumns = {}
            $scope.sumColumns = {}
            $scope.sourceName = '';
            $scope.properties = false
            $scope.showCustomFilterBox = false
            $scope.active = {};
            $scope.listSource = false;
            $scope.reconEdit = false;
            $scope.showCustomFilterBox = false;
            $scope.recon = {}
            $scope.nameErrorMsg = false;
            $scope.editingSource = false;
            $rootScope.flowelements = []
            $rootScope.activeFlow = {}
            $scope.unusedColumn = '';
            $scope.initiVaiables();
            // $scope.initGrid()
        }


        $scope.cloneRecon = function (recon) {
            $uibModal.open({
                templateUrl: '/app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance) {
                    $scope.deleteTitle = $rootScope.resources.confirmation
                    $scope.deleteMsg = $rootScope.resources['cloneMsg']
                    $scope.submit = function () {
                        $scope.cloneSrc = true;
                        var perColConditions = {}
                        perColConditions ['reconName'] = recon['reconName'];
                        perColConditions['cloneSrc'] = $scope.cloneSrc;
                        perColConditions['reconId'] = recon['reconId'];
                        $rootScope.openModalPopupOpen()
                        ReconsService.cloneSelectedRecon('dummy', perColConditions, function (data) {
                            $rootScope.openModalPopupClose();
                            $scope.refreshReconView();
                            $scope.removeProcess();
                            $rootScope.showMessage('Clone', data, 'success')
                        })
                        $uibModalInstance.dismiss('cancel');
                    }
                    $scope.cancel = function () {
                        $scope.cloneSrc = false;
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            })
        }

        $scope.refreshReconView = function () {
            $scope.sourceDataHash = {};
            $scope.distinctReconProcess = [];
            $scope.dRPLength = {};
            $scope.dRPData = [];
            $scope.recon = {}
            $scope.reconDetails = []
            $scope.sources = []
            $scope.image = {}
            $scope.listSource = false
            /*var perColConditions = {
                'perColConditions': {
                    'reconProcess': 'BSP'
                }
            }*/
            // , 'query': perColConditions
            ReconsService.get(undefined, {'skip': 0, 'limit': 300}, function (data) {
                $scope.reconDetails = data['data']; var length = 0;
                angular.forEach(data['data'], function (k, v) {
                    if ($scope.distinctReconProcess.indexOf(k['reconProcess']) == -1) {
                        $scope.distinctReconProcess.push(k['reconProcess'])
                        $scope.image[k['reconProcess']] = false
                    }
                });
                $scope.dRPData = [];
                angular.forEach($scope.distinctReconProcess, function(a,b) {
                    var tmpObj = {process: a, recons: []};
                    $scope.dRPLength[a] =0;
                    angular.forEach($scope.reconDetails, function (v, k) {
                        if (v['reconProcess'] == a) {
                            $scope.dRPLength[a]++;
                            tmpObj.recons.push(a);
                        }
                    });
                    $scope.dRPData.push(tmpObj);
                });
            })
            ReconProcessService.get(undefined, undefined, function (data) {
                angular.forEach(data['data'], function (v, k) {
                    if (v['imagePath'] != undefined) {
                        $scope.image[v['reconProcess']] = true;
                    }
                });
            });
        }

        $scope.refreshReconView();
        $scope.initProcess()

        $scope.getProcesRecons = function (index) {
            $scope.processRecons = []
            $scope.process = $scope.distinctReconProcess[index]
            $scope.expanded = true
            angular.forEach($scope.reconDetails, function (v, k) {
                if (v['reconProcess'] == $scope.distinctReconProcess[index]) {
                    $scope.processRecons.push(v)
                }
            })
        }

        $scope.removeProcess = function (index) {
            $scope.expanded = false
            $scope.processRecons = []
            $scope.process = ''
        }

        $scope.uploadRecon = function (index) {
            $uibModal.open({
                templateUrl: '/app/components/notifications/fileupload.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService, ReconProcessService) {
                    $scope.title = $rootScope.resources['reconImgUpload']
                    $scope.upload = function () {
                        var file = $scope.uploadFile;
                        var uploadUrl = "/api/no_auth/image/upload"; //Url of webservice/api/server
                        var filePath = "/files/reconImg"
                        fileUploadService.uploadFileToUrl(file, uploadUrl,
                            {
                                reconId: $scope.recon._id,
                            }).then(function (data) {
                            $scope.post = data.msg;
                            $rootScope.openModalPopupClose()
                            $rootScope.showMessage($rootScope.resources['image'], $rootScope.resources['imageUploadMsg'], 'success');
                            $uibModalInstance.dismiss('cancel');
                            var dataR = {}
                            dataR['imagePath'] = filePath + '/' + data['msg']['fileName']
                            dataR['reconProcess'] = $scope.distinctReconProcess[index]
                            ReconProcessService.saveProcessDetail('dummy', dataR, function (data) {
                                $scope.image[$scope.distinctReconProcess[index]] = true
                            })
                        }).catch(function () {
                            $scope.error = 'unable to get posts';
                        });

                    }

                    $scope.submit = function () {
                        $scope.redirect(recon)
                    }

                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
        }


        $scope.uploadFilters = function () {
            // if (!angular.isDefined($scope.feedDef.filters)) {
            //     $scope.feedDef['filters'] = []
            // }
            $scope.deleteModel = $uibModal.open({
                templateUrl: 'app/components/notifications/fileupload.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.title = "File Upload"

                    $scope.upload = function () {
                        var file = $scope.uploadFile;
                        var uploadUrl = "/api/no_auth/filter/upload"; //Url of webservice/api/server
                        var uploadUrl = "/api/utilities/filter/upload";

                        fileUploadService.uploadFileToUrl(file, uploadUrl, {
                                reconId: $scope.recon._id
                            }).then(function (data) {
                            $scope.post = data.msg;
                            $rootScope.openModalPopupClose()
                            $rootScope.displayMessage('File Uploaded Successfully', 'md', 'success');
                            $uibModalInstance.dismiss('cancel');
                            $scope.plate = true
                            if (angular.isDefined(file)) {
                                var query = {
                                    'reconId': $scope.recon._id,
                                    'source_id': $scope.sourceName,
                                    'filter': true,
                                    'fileName': file.name
                                }
                                SourceReferenceService.loadSourceRef('dummy', query, function (data) {
                                     console.log(data);
                                    angular.forEach(data, function (k, v) {
                                        if ($scope.feedDef.filters.indexOf(k) == -1) {
                                            $scope.feedDef.filters.push(k)
                                        }
                                    })
                                    //$scope.feedDef.filters = data
                                    $scope.updateDerivedCols(data)
                                    // $scope.updateSourceReference($scope.feedDef)
                                }, function (err) {
                                    console.log(err.msg)
                                })
                            }
                            $scope.showCustomFilterBox = !$scope.showCustomFilterBox
                            $scope.filterType = ''
                            $scope.properties = false

                        }).catch(function () {
                            $scope.error = 'unable to get posts';
                        });
                    }


                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
        }

        $scope.updateSourceReference = function (data) {
            if (Object.keys(data).indexOf('_id')) {
                SourceReferenceService.put($scope.sourceName, data, function (data) {
                    if(data) {
                        console.log(data)
                        $rootScope.showMessage("Saved Successfully", 'success');
                    }
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                });
            }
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
                suppressFieldDotNotation: true,
                rowSelection: 'multiple',
                defaultColDef: {
                    width: 100,
                    filter: 'agTextColumFilter'
                },
                onCellDoubleClicked: cellFocused,
            };
            $scope.getFields();
        }


        $scope.createFlow = function () {
            query = {
                'reconId': $scope.recon._id
            }
            ReconsService.processRecon($scope.recon._id,  query, function (data) {
                $rootScope.showMessage('Save Recon', data, 'success');
                $scope.initProcess();
                $scope.refreshReconView();
            });
            /*FlowsService.generateFlow('dummy', query, function (data) {
                $rootScope.showMessage('Flow', data, 'success');
                $scope.initProcess()
                $scope.refreshReconView()
            })*/
        }


        $scope.initGrid();
        $scope.createRecon = function (data) {
            $scope.create = true;
            $scope.present = 'defineSource';
            $scope.next = 'selectMatchColumns';
        };


        $scope.downloadFile = function () {
            query = {
                'reconName': $scope.recon.reconName,
                'reconProcess': $scope.recon.reconProcess,
                'reconId': $scope.recon._id
            }
            MatchRuleReferenceService.downloadReports('dummy', query, function (data) {
                var filePath = 'files/Outputs/'
                filePath = filePath + data
                $window.open(filePath)
            }, function (err) {
                $rootScope.showMessage('Download', err.msg, 'error');
            });
        }

        $scope.exportRecon = function(recon) {
            $rootScope.openModalPopupOpen();
            $http.post('/api/recon_export/'+recon._id+'/exportrecon', {},
                {headers: {"Content-Type": "application/json"}}).then(function (response) {
                    $rootScope.openModalPopupClose();
                $window.open(response.data.msg);
            });
        }

        $scope.editRecon = function (recon) {
            $scope.sources = [];
            $scope.reconEdit = true
            $scope.initiVaiables();
            $scope.recon = recon;
            angular.forEach($scope.reconDetails, function (v, k) {
                if (v.reconName == recon.reconName) {
                    $scope.sources = v.sources
                }
            });
            $scope.sources = recon.sources;
            $scope.createRecon()
            $scope.listSource = true
            $scope.properties = false;
            $scope.displayColumns = { used: [], unused: [] };
            $scope.getDisplayColumns(recon.reconId || recon._id);
            $scope.getSourceColumnHash(recon);
        }
        $scope.sourceHash = {};
        $scope.getSourceColumnHash = function (recon) {
            $scope.sourceHash = {}; $scope.sourceDataHash = {};
            var query = {'perColConditions': {reconId: $scope.recon._id}};
            SourceReferenceService.get(undefined, {'query': query, limit: 100, skip: 0}, function (data) {
                angular.forEach(data.data, function(a,b) {
                    var tmpFeeds =[];
                    angular.forEach(a.feedDetails, function (c,d) {
                       tmpFeeds.push(c.fileColumn);
                    });
                    if($scope.currentSourceName === a.source){
                        $scope.feedDetails = a.feedDetails;
                    }
                    angular.forEach(a.derivedColumns, function (e,f) {
                        tmpFeeds.push(e)
                    });
                    $scope.sourceDataHash[a._id] = a.source;
                    $scope.sourceHash[a.source] = tmpFeeds.reduce(function(a,b){if(a.indexOf(b)<0)a.push(b);return a;},[]).sort();
                });
                console.log($scope.sourceHash,"sourcehash");
            });
        }
        
        function getRandomColor() {
            var letters = 'BCDEF'.split('');
            var color = '#';
            for (var i = 0; i < 6; i++) {
                color += letters[Math.floor(Math.random() * letters.length)];
            }
            return color;
        }

        $scope.getDisplayColumns = function (reconid) {
            if (!$scope.displayColumns) {
                $scope.displayColumns = { used: [], unused: [] };
            }
            ReconsService.getDisplayColumns('dummy', { reconId: reconid}, function (data) {
                if (data && (data.used || data.unused)) {
                    $scope.displayColumns = { used: data.used || [], unused: data.unused || [] };
                }
            }, function (err) {
                console.log(err);
                if ($scope.displayColumns) {
                    $scope.displayColumns.used = $scope.displayColumns.used || [];
                    $scope.displayColumns.unused = $scope.displayColumns.unused || [];
                }
            })
        }

        $scope.marginLeft = 0;
        $scope.getStyle = function (index) {

            if (index = 0) {
                $scope.marginLeft = $scope.marginLeft + 110
            }
            else {
                $scope.marginLeft = $scope.marginLeft + 600
            }
            return {
                'margin-left': $scope.marginLeft
            }
        }
        var strongRegex = new RegExp("^[a-zA-Z0-9-_]+$");
        $scope.checkReconName = function (name) {
            if (strongRegex.test(name) == true) {
                $scope.nameErrorMsg = false
            } else {
                $scope.nameErrorMsg = true
            }
        }
        $scope.updateReconDetails = function () {
            $scope.recon.sources = $scope.sources
            if ($scope.recon._id) {
                if ($scope.displayColumns) {
                    $scope.recon['displayColumns'] = $scope.displayColumns.used;
                }
                ReconsService.put($scope.recon._id, $scope.recon, function (data) {
                    $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                });
            } else {
                ReconsService.post($scope.recon, function (data) {
                    $scope.recon = data;
                });
            }
        }

        $scope.spliceDisplayColumns = function(index) {
            $scope.displayColumns.splice(index, 1);
        }

        $scope.nextStep = function (present) {
            $scope.prev = present;
            $scope.present = $scope.next;
            $scope.next = $scope.configurationSteps[$scope.configurationSteps.indexOf($scope.next) + 1];
            $scope.active[present] = true;
            if ($scope.prev == 'defineSource') {
                // $scope.recon.sourceCount = $scope.sourceDetails.length;
                $scope.updateReconDetails()
                var perColConditions = {
                    'perColConditions': {
                        'reconId': ($scope.recon._id) ? $scope.recon._id: $scope.recon.id,
                    }
                }

                MatchRuleReferenceService.get(undefined, {'query': perColConditions}, function (data) {
                    if (data['total'] == 0) {
                        $scope.selectMatchType()
                    } else {
                        $rootScope.flowelements = data['data'][0]['Rules'];
                        if ($rootScope.flowelements.length > 0) {
                            angular.forEach($rootScope.flowelements, function (a, b) {
                                a['active'] = false
                                a['connections'] = (angular.isDefined(a['connections'])) ? a['connections'] : [];
                                $rootScope[a['Id']] = new flowchart.ChartViewModel({
                                    'nodes': a['nodes'],
                                    'connections': a['connections']
                                });
                                a['filters'] = (a['filters']) ? a['filters'] : {};
                                angular.forEach(a.flowSources, function(c,d){
                                    a.filters[c] = (a.filters[c] && a.filters[c].length > 0) ? a.filters[c] : [];
                                });
                            })
                            $rootScope.activeFlow = $rootScope.flowelements[0]
                            $rootScope.flowelements[0]['active'] = true
                        } else {
                            $scope.selectMatchType();
                        }
                    }
                }, function (err) {
                    $rootScope.showErrorMsg(err.msg)
                })
            }

            if ($scope.prev == 'selectMatchColumns') {
                $rootScope.openModalPopupOpen()
                var completeRules = []
                var perColConditions = {
                    'perColConditions': {
                        'reconName': $scope.recon.reconName,
                        'reconProcess': $scope.recon.reconProcess
                    }
                }
                var flowdata = {}
                flowdata = {
                    'reconName': $scope.recon.reconName,
                    'reconProcess': $scope.recon.reconProcess
                }
                angular.forEach($rootScope.flowelements, function (val, key) {
                    var tmpObj = {
                        'Id': val['Id'],
                        'title': val['title'],
                        'flowSources': val['flowSources'],
                        'nodes': $rootScope[val['Id']]['data']['nodes'],
                        'connections': $rootScope[val['Id']]['data']['connections']
                    };
                    if (val['_filters']) {
                        tmpObj['filters'] = val['_filters'];
                    }
                    if (val['dropDuplicates']) {
                        tmpObj['dropDuplicates'] = val['dropDuplicates'];
                    }
                });
                flowdata['Rules'] = completeRules;

                MatchRuleReferenceService.get(undefined, {'query': perColConditions}, function (data) {
                    console.log(data)
                    if (data['total'] == 1) {
                        data = data['data'][0]
                        /*MatchRuleReferenceService.put(data._id, flowdata, function (data) {
                            $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                        }, function (err) {
                            $rootScope.showMessage('Save', err.msg, 'error');
                        });*/
                    } else {
                        MatchRuleReferenceService.post(flowdata, function (data) {
                            console.log(data);
                        });
                    }
                    var dataR = {}
                    dataR.reconId = $scope.recon._id
                    dataR.matchRules = $scope.ruleDefined
                    //MatchRuleReferenceService.getSelectedColumns($scope.matchId, dataR, function (data) {
                    MatchRuleReferenceService.getSelectedColumns("dummy", dataR, function (data) {
                        $rootScope.openModalPopupClose()
                        $scope.sourceData = data;
                        $scope.sorcesDataSrc = $scope.sourceData['souces']
                        delete($scope.sourcesData['souces'])
                    }, function (err) {
                        $rootScope.openModalPopupClose()
                        $rootScope.showMessage('Job Error', err.msg, 'error');
                    });
                })
            }
            if ($scope.prev == 'defineSumColumns') {
                var data = {}
                data.reconId = $scope.recon._id
                data.matchRules = $scope.ruleDefined
                data.sumColumns = $scope.sourceData
                $scope.matchSummary = {}
                $rootScope.openModalPopupOpen()
                //MatchRuleReferenceService.saveMatchRule($scope.matchId, data, function (data) {
                MatchRuleReferenceService.saveMatchRule("dummy", data, function (data) {
                    $scope.matchSummary = data
                    $rootScope.openModalPopupClose()

                }, function (err) {
                    $rootScope.openModalPopupClose();
                    $rootScope.showMessage('Save', err.msg, 'error');
                })
            }
        };

        $scope.previousStep = function (present) {
            $scope.next = present;
            $scope.present = $scope.prev;
            $scope.active[present] = false;
            if ($scope.configurationSteps.indexOf($scope.prev) != 0) {
                $scope.prev = $scope.configurationSteps[$scope.configurationSteps.indexOf($scope.next) - 2];
            }
            if ($scope.present == 'selectMatchColumns') {
                $scope.resultGridOptions.columnDefs = []
                $scope.resultGridOptions.rowData = null;
                $scope.resultGridOptions.api.setRowData = $scope.gridOptions.rowData
                $scope.resultGridOptions.api.columnDefs = $scope.gridOptions.columnDefs;
                $scope.sourceData = {}
            }
        };

        /*Extract Data Code*/
        $scope.extractData = function () {
            var query = {'perColConditions': {'source': $scope.sourceName, 'reconId': $scope.recon._id}};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.currentSourceData = data.data[0];
                if ($scope.currentSourceData.filterMergeData && $scope.currentSourceData.filterMergeData.length > 0) {
                    $scope.currentFilterMergeData = $scope.currentSourceData.filterMergeData[0];
                    angular.forEach($scope.currentSourceData.filterMergeData, function(val, key){
                        if (val._filterIndexId === $scope.gridOptions.api.getSelectedNodes()[0].rowIndex ) {
                            $scope.currentFilterMergeData = val;
                        }
                    });
                }
                if ($scope.currentFilterMergeData && $scope.currentFilterMergeData._filterIndexId === $scope.gridOptions.api.getSelectedNodes()[0].rowIndex) {
                    $scope.selectedFilterRow = {rowIndex: $scope.currentFilterMergeData._filterIndexId}
                    $scope.filterHeaderCols = $scope.currentFilterMergeData.filterData;
                } else {
                    if (!$scope.gridOptions.api.getSelectedNodes() || $scope.gridOptions.api.getSelectedNodes().length !== 1) {
                        $rootScope.showMessage('Alert', 'Please select single record', 'error');
                        return false;
                    }
                    $scope.selectedFilterRow = $scope.gridOptions.api.getSelectedNodes()[0];

                    $scope.filterHeaderCols = [];
                    var recordData = $scope.selectedFilterRow.data;
                    /*angular.forEach(recordData, function (val, key) {
                        $scope.filterHeaderCols.push({key: key.trim(), val: val});
                    });*/
                    $scope.filterHeaderCols.push({key: '', val: ''});
                }

                $uibModal.open({
                    templateUrl: 'extractData.html',
                    windowClass: 'modal show modalDialogCenter',
                    backdrop: 'static',
                    backdropClass: 'show',
                    scope: $scope,
                    keyboard: false,
                    size: 'lg',
                    controller: function ($scope, $rootScope, $uibModalInstance) {
                        $scope.cancel = function () {
                            $uibModalInstance.dismiss('cancel')
                        }
                        $scope.saveFilterData = function () {
                            var query = {};
                            query.reconId = $scope.currentSourceData.source;
                            query.source_id = $scope.currentSourceData._id;
                            query.filterMergeData = ($scope.currentSourceData.filterMergeData &&
                                $scope.currentSourceData.filterMergeData.length > 0) ? $scope.currentSourceData.filterMergeData : [];

                            if (query.filterMergeData.length > 0) {
                                angular.forEach(query.filterMergeData, function (src) {
                                    if (src._filterIndexId === $scope.selectedFilterRow.rowIndex) {
                                        src.filterData = $scope.filterHeaderCols;
                                    } else {
                                        query.filterMergeData.push({
                                            _filterIndexId: $scope.selectedFilterRow.rowIndex,
                                            filterData: $scope.filterHeaderCols
                                        });
                                    }
                                });
                            } else {
                                query.filterMergeData.push({
                                    _filterIndexId: $scope.selectedFilterRow.rowIndex,
                                    filterData: $scope.filterHeaderCols
                                });
                            }

                            SourceReferenceService.updateSourceDetails('dummy', query, function (data) {
                                $scope.cancel();
                                $rootScope.showMessage('Success', 'Updated successfully.', 'success');
                            });
                        }
                    }
                })
            });
        }

        /*Extract Data From File Code*/
        $scope.extractFileData = function () {
            var query = {'perColConditions': {'source': $scope.sourceName, 'reconId': $scope.recon._id}};

            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.currentSourceData = data.data[0];
                if ($scope.currentSourceData.fileMergeData && $scope.currentSourceData.fileMergeData.length > 0) {
                    $scope.currentFileMergeData = $scope.currentSourceData.fileMergeData[0];
                    $scope.fileName = $scope.currentFileMergeData._fileName;
                } else {
                    $scope.fileName = $scope.sampleData.fileName;
                    $scope.filterHeaderCols = [];
                    $scope.filterHeaderCols.push({key: '', val: ''});
                }

                $uibModal.open({
                    templateUrl: 'extractFileData.html',
                    windowClass: 'modal show modalDialogCenter',
                    backdrop: 'static',
                    backdropClass: 'show',
                    scope: $scope,
                    keyboard: false,
                    size: 'lg',
                    controller: function ($scope, $rootScope, $uibModalInstance) {
                        $scope.cancel = function () {
                            $uibModalInstance.dismiss('cancel')
                        }
                        $scope.saveFilterData = function () {
                            var query = {};
                            query.source_id = $scope.currentSourceData._id;
                            query.reconId = $scope.currentSourceData.reconId;
                            query.fileMergeData = ($scope.currentSourceData.fileMergeData &&
                                $scope.currentSourceData.fileMergeData.length > 0) ? $scope.currentSourceData.fileMergeData : [];

                            if (query.fileMergeData.length > 0) {
                                angular.forEach(query.fileMergeData, function (src) {
                                    if (src._fileName === $scope.fileName) {
                                        src.filterData = $scope.filterHeaderCols;
                                    } else {
                                        query.fileMergeData.push({
                                            _fileName: $scope.fileName,
                                            filterData: $scope.filterHeaderCols
                                        });
                                    }
                                });
                            } else {
                                query.fileMergeData.push({
                                    _fileName: $scope.fileName,
                                    filterData: $scope.filterHeaderCols
                                });
                            }
                            SourceReferenceService.updateSourceDetails('dummy', query, function (data) {
                                $scope.cancel();
                                $rootScope.showMessage('Success', 'Updated successfully.', 'success');
                            });
                        }
                    }
                })
            });
        }


        /*Enrich Columns Data Code*/
        $scope.getSourceColumns = function (source) {
            $scope.targetSourceCols = [];
            var query = {'perColConditions': {'source': source}};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.targetSourceCols = data.data[0].feedDetails;
                if ($scope.currentEnrichData.enrichColumns) {
                    angular.forEach($scope.targetSourceCols, function (col) {
                        angular.forEach($scope.currentEnrichData.enrichColumns, function (target) {
                            if (col.fileColumn === target) {
                                col.selected = true;
                            }
                        });
                    });
                }
                angular.forEach(data.data[0].derivedColumns, function(k, v){
                    $scope.targetSourceCols.push({fileColumn: k});
                })
            });
        }
        $scope.enrichColumnsData = function () {
            $scope.currentEnrichData = {source: '', keyColumns: [{dataFields: '', lookupFields: ''}], enrichColumns: []};
            var query = {'perColConditions': {'source': $scope.sourceName, 'reconId': $scope.recon._id}};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.sourceCols = data.data[0].feedDetails;
                angular.forEach(data.data[0].derivedColumns, function(col) {
                    $scope.sourceCols.push({UIDisplayName: col, fileColumn: col});
                });
                $scope.currentSourceData = data.data[0];
                if ($scope.currentSourceData.enrichColumnsData && $scope.currentSourceData.enrichColumnsData.length > 0) {
                    $scope.currentEnrichData = $scope.currentSourceData.enrichColumnsData[0];
                    $scope.getSourceColumns($scope.currentEnrichData.source);
                    if(!$scope.currentEnrichData.keyColumns || $scope.currentSourceData.enrichColumnsData.length === 0) {
                        $scope.currentEnrichData.keyColumns = [];
                        $scope.currentEnrichData.keyColumns.push({dataFields: '', lookupFields: ''});
                    }
                }
            });
            $scope.sourceList = [];
            angular.forEach($scope.sources, function(a,b) {
                if (a !== $scope.sourceName) {
                    $scope.sourceList.push(a);
                }
            })

            $uibModal.open({
                templateUrl: 'enrichColumnsData.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'lg',
                controller: function ($scope, $rootScope, $uibModalInstance) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }
                    $scope.saveSourceColumnsData = function () {
                        var isEmpty = false;
                        angular.forEach($scope.currentEnrichData.keyColumns, function(a,b) {
                            if (a.dataFields === '' || a.lookupFields === '') {
                                isEmpty = true; return false;
                            }
                        });
                        if (isEmpty) {
                            $rootScope.showMessage('Error', 'All fields required in key columns', 'error');
                            return false;
                        }
                        var joinColumn = [];
                        angular.forEach($scope.targetSourceCols, function (col) {
                            if (col.selected) {
                                joinColumn.push(col.fileColumn);
                            }
                        });
                        var query = {};
                        query.source_id = $scope.currentSourceData._id;
                        query.reconId = $scope.currentSourceData.reconId;
                        query.enrichColumnsData = ($scope.currentSourceData.enrichColumnsData &&
                            $scope.currentSourceData.enrichColumnsData.length > 0) ? $scope.currentSourceData.enrichColumnsData : [];
                        if (query.enrichColumnsData.length > 0) {
                            var match = false;
                            angular.forEach(query.enrichColumnsData, function (src) {
                                if (src.source === $scope.currentEnrichData.source) {
                                    src.enrichColumns = joinColumn;
                                    src.keyColumns = $scope.currentEnrichData.keyColumns;
                                    match = true;
                                }
                            });
                            if(!match) {
                                query.enrichColumnsData.push({source: $scope.source, enrichColumns: joinColumn, keyColumns: $scope.currentEnrichData.keyColumns});
                            }
                        } else {
                            query.enrichColumnsData.push({source: $scope.currentEnrichData.source, enrichColumns: joinColumn, keyColumns: $scope.currentEnrichData.keyColumns});
                        }
                        SourceReferenceService.updateSourceDetails('dummy', query, function (data) {
                            $scope.cancel();
                            $rootScope.showMessage('Success', 'Updated successfully.', 'success');
                        }, function(error){
                            $rootScope.showMessage('Error', error, 'error');
                        });
                    }
                }
            })
        }

        /*Enhance Data Code*/
        $scope.getColumns = function (source) {
            $scope.masterSource = source;
            var query = {'perColConditions': {'source': source, sourceType : "masterdata",}};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.masterCols = data.data[0].feedDetails;
                if ($scope.currentMasterMergeData) {
                    angular.forEach($scope.masterCols, function (col) {
                        angular.forEach($scope.currentMasterMergeData.join, function (master) {
                            if (col.fileColumn === master) {
                                col.selected = true;
                            }
                        });
                    });
                }
            });
        }
        $scope.enhanceData = function () {
            var query = {};
            MasterDataServices.get(undefined, {'query': query}, function (data) {
                    $scope.masterData = data.data;
                }, function (err) {
                    $rootScope.showMessage('Error', err.msg, 'error');
                }
            );
            var query = {'perColConditions': {'source': $scope.sourceName, 'reconId': $scope.recon._id}};
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                $scope.currentSourceData = data.data[0];
                $scope.sourceCols = data.data[0].feedDetails;
                // derived column added in the feed columns
                angular.forEach(data.data[0].derivedColumns, function(col) {
                    $scope.sourceCols.push({UIDisplayName: col, fileColumn: col});
                });
                if ($scope.currentSourceData.masterMergeData && $scope.currentSourceData.masterMergeData.length > 0) {
                    $scope.currentMasterMergeData = $scope.currentSourceData.masterMergeData[0];
                    $scope.source = $scope.currentMasterMergeData.source;
                    $scope.getColumns($scope.source);
                }
                if ($scope.currentMasterMergeData) {
                    angular.forEach($scope.sourceCols, function (col) {
                        angular.forEach($scope.currentMasterMergeData.merge, function (master) {
                            if (col.fileColumn === master.source) {
                                col.masterColumn = master.master;
                            }
                        });
                    });
                }
            });
            $uibModal.open({
                templateUrl: 'enhanceData.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'lg',
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }
                    $scope.saveMergeData = function () {
                        var mergeData = [];
                        var joinColumn = [];
                        angular.forEach($scope.sourceCols, function (col) {
                            var tmpObj = {source: '', master: ''};
                            if (col.masterColumn && col.masterColumn !== '') {
                                tmpObj.source = col.fileColumn;
                                tmpObj.master = col.masterColumn;
                                mergeData.push(tmpObj);
                            }
                        });
                        angular.forEach($scope.masterCols, function (col) {
                            if (col.selected) {
                                joinColumn.push(col.fileColumn);
                            }
                        });
                        if (mergeData.length === 0) {
                            $rootScope.showMessage('Error', 'Please select the columns in merge data tab', 'error');
                            return false;
                        }
                        var query = {};
                        query.source_id = $scope.currentSourceData._id;
                        query.reconId = $scope.currentSourceData.reconId;
                        query.masterMergeData = ($scope.currentSourceData.masterMergeData &&
                            $scope.currentSourceData.masterMergeData.length > 0) ? $scope.currentSourceData.masterMergeData : [];

                        if (query.masterMergeData.length > 0) {
                            angular.forEach(query.masterMergeData, function (src) {
                                if (src.source === $scope.masterSource) {
                                    src.merge = mergeData;
                                    src.join = joinColumn;
                                }
                            });
                        } else {
                            query.masterMergeData.push({source: $scope.masterSource, merge: mergeData, join: joinColumn});
                        }
                        SourceReferenceService.updateSourceDetails('dummy', query, function (data) {
                            $scope.cancel();
                            $rootScope.showMessage('Success', 'Updated successfully.', 'success');
                        });
                    }
                }
            })
        }

        $scope.setStartLastRow = function (setrow) {
            $scope.setrow = setrow;
            if ($scope.gridOptions.api.getSelectedNodes() && $scope.gridOptions.api.getSelectedNodes().length === 1) {
                if ($scope.recon._id) {
                    var query = {
                        'perColConditions': {
                            'reconId': $scope.recon._id,
                            'source': $scope.sourceName
                        }
                    };
                    SourceReferenceService.get(undefined, {'query': query}, function (data) {
                        $scope.selectedFilterRow = $scope.gridOptions.api.getSelectedNodes()[0];
                        $uibModal.open({
                            templateUrl: 'setStartLastRow.html',
                            windowClass: 'modal show modalDialogCenter',
                            backdrop: 'static',
                            backdropClass: 'show',
                            scope: $scope,
                            keyboard: false,
                            size: 'lg',
                            controller: function ($scope, $rootScope, $uibModalInstance) {
                                $scope.cancel = function () {
                                    $uibModalInstance.dismiss('cancel')
                                }
                                $scope.saveFilterData = function (da) {
                                    var query = {};
                                    query.source_id = data.data[0]._id;
                        query.reconId = data.data[0].reconId;
                                    query[$scope.setrow] = da;
                                    SourceReferenceService.updateSourceDetails('dummy', query, function (sdata) {
                                        $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                                        $scope.cancel();
                                    }, function (err) {
                                        $rootScope.showMessage('Save', err.msg, 'error');
                                    });
                                }
                            }
                        })
                    }, function (err) {
                        $rootScope.showMessage('Save', err.msg, 'error');
                    });
                }
            } else {
                $rootScope.showMessage('Alert', 'Please select single record', 'error');
            }
        }

        $scope.setAsHeader = function (sourceName) {
            if ($scope.gridOptions.api.getSelectedNodes() && $scope.gridOptions.api.getSelectedNodes().length === 1) {
                if ($scope.recon._id) {
                    var query = {
                        'perColConditions': {
                            'reconId': $scope.recon._id,
                            'source': $scope.sourceName
                        }
                    };
                    SourceReferenceService.get(undefined, {'query': query}, function (data) {
                        var da = [];
                        var recordData = $scope.gridOptions.api.getSelectedNodes()[0].data;
                        angular.forEach(recordData, function (val, key) {
                            if (typeof val === 'string') {
                                da.push(val.trim());
                            } else {
                                da.push(val);
                            }
                        });
                        var query = {};
                        query.source_id = data.data[0]._id;
                        query.reconId = data.data[0].reconId;
                        query.headerColumns = da;
                        query._rowIndex = $scope.gridOptions.api.getSelectedNodes()[0].rowIndex + '';
                        SourceReferenceService.updateSourceDetails('dummy', query, function (sdata) {
                            $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                        }, function (err) {
                            $rootScope.showMessage('Save', err.msg, 'error');
                        });
                    }, function (err) {
                        $rootScope.showMessage('Save', err.msg, 'error');
                    });
                }
            } else {
                $rootScope.showMessage('Alert', 'Please select single record', 'error');
            }
        }
        $scope.skipRowFunction = function () {
            $scope.selectedRows = $scope.gridOptions.api.getSelectedNodes()
            $scope.skiprows = $scope.selectedRows[0].childIndex + 1
            if ($scope.selectedRows.length > 1) {
                $scope.skipfooter = $scope.gridOptions.api.getDisplayedRowCount() - $scope.selectedRows[1].childIndex

            }
            console.log($scope.skiprows)
            console.log($scope.skipfooter)
            var query = {}
            query = {
                'fileName': $scope.fileName,
                'skiprows': $scope.skiprows,
                'skipfooter': $scope.skipfooter,
                'reconName': $scope.recon.reconName,
                'reconProcess': $scope.recon.reconProcess,
                'source': $scope.sourceName
            }
            SourceReferenceService.skipRows('dummy', query, function (data) {
                if (data) {
                    $scope.updateDetails(data);
                }
                $rootScope.openModalPopupClose()
                $scope.fileUploaded = true;
                $rootScope.displayMessage('Rows Skipped Successfully', 'md', 'success');

            });
        }

        $scope.initializeCustomFilter = function () {
            $scope.showCustomFilterBox = true
        }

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
                    'reconId': $scope.recon._id,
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
                    $scope.showCustomFilterBox = false
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                }
            );
        }
        $scope.addFeedDefFilters = function () {
            $scope.feedDef.filters.push('')
        }
        $scope.updateMC = function(source) {
            $scope.matchCSources.push(source);
        }
        // $scope.addFeedMatchCriteria = function (matchC) {
        //     $scope.matchCSources.splice($scope.matchCSources.indexOf(matchC.source), 1);
        //     if ($scope.matchCSources.length === 0 ){
        //         matchC.condition = '';
        //     }
        //     $scope.feedDef.matchCriteria.push({source: matchC.source, match: matchC.match, condition: matchC.condition });
        //     $scope.matchC.source = ''; $scope.matchC.match = ''; $scope.matchC.condition = '';
        // }
        $scope.addFeedMatchCriteria = function (matchC) {
            // console.log("matchC", matchC);
            // $scope.matchCSources.splice($scope.matchCSources.indexOf(matchC.source), 1);
            if ($scope.matchCSources.length === 0 ){
                matchC.condition = '';
            }
            if(!matchC.filter)
            matchC.filter = [];
            // matchC.matchCriteria
            if(!matchC.matchCriteria){
                matchC.matchCriteria = [];
            }
            // debugger
            matchC.matchCriteria.push({source: matchC.source, match: matchC.match, condition: matchC.condition, filter: matchC.filter });
            // $scope.feedDef.matchCriteria.push({source: matchC.source, match: matchC.match, condition: matchC.condition, filter: matchC.filter });
                // $scope.matchC.source = ''; $scope.matchC.match = ''; $scope.matchC.condition = ''; $scope.matchC.filter = '';
        //    angular.forEach($scope.users,function(user,index){
        //        if(user.source == matchC.matchCriteria[index].source){
        //         user.matchCriteria.push(matchC.matchCriteria)
        //        }
        //    })
        }

        $scope.saveProperties = function (data) {
            // debugger
            data.filters = data.filters.filter(function(e) {return e} )
            if ($scope.addSource) {
                if ($scope.sources.indexOf($scope.sourceName) == -1 && $scope.sourceName != '') {
                    $scope.sources.push($scope.sourceName)
                }
            }
            if (!data || !data._id ) { return false; }
            $scope.properties = false;
            // data.matchCriteria =  $scope.users.length === 0 && $scope.users[0].filter ? $scope.users : [];
            data.matchCriteria = $scope.users;
            SourceReferenceService.put(data._id, data, function (data) {
                $scope.updateDerivedCols($scope.feedDef.filters)
                $scope.feedDetails = $scope.feedDef.feedDetails
                $scope.oldSourceName = $scope.sourceName
                $scope.sourceName = $scope.feedDef._id;
                $scope.raiseError = data.raiseError;
                // $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
            }, function (err) {
                $rootScope.showMessage('Save', err.msg, 'error');
            });
            $scope.users = [{}]
        };

        $scope.addSourceToRecon = function () {
            console.log('add button clicked');
            if ($scope.oldSourceName != $scope.sourceName && $scope.oldSourceName != undefined) {
                var index = $scope.sources.indexOf($scope.oldSourceName)
                $scope.sources[index] = $scope.sourceName
                $scope.updateReconDetails()
            }
            $scope.newStrbutton = true;
            $scope.listSource = true;
            $scope.customFilters = []
            // $scope.saveProperties($scope.feedDef);
            $scope.addSource = false
            $scope.editingSource = false;
            SourceReferenceService.saveSourceDetails('dummy',
                {reconId: ($scope.recon._id) ? $scope.recon._id : $scope.recon.id, sourceId: $scope.sourceName, loadType: $scope.dropdowA, delimiter:$scope.dropdowB, sourceMsg:$scope.message, FileId:$scope.source.id, isHeaderLess:$scope.check},
                function (data) {
                if (data) {
                    if($scope.recon._id) {
                        $scope.recon.reconId = $scope.recon._id;
                    }
                    $scope.sourceDataHash[data._id] = data.source;
                    $rootScope.showMessage('Save', $scope.resources.updateSuccess, 'success');
                    $scope.sources = (!$scope.sources) ? [] : $scope.sources;
                    if ($scope.sources.indexOf(data._id) == -1 && data._id !== '') {
                        $scope.sourceDataHash[data._id] = data.source;
                        $scope.sources.push(data._id);
                    } else {
                        $rootScope.showMessage('Error', $scope.resources.sourceAlreadyExist, 'error');
                    }
                }
            }, function (error) {
                $rootScope.showMessage('Error', error.msg, 'error');
            });
            $scope.sourceName = '';
            $scope.loadType = '';
        }

        // $scope.cancelProperties = function () {
        //     if (!$scope.addSource) {
        //         $scope.listSource = true
        //     }
        //     else {
        //         $scope.listSource = false
        //     }
        //     $scope.properties = false
        // }
        $scope.getSourceList = function (source) {
            SourceDataService.get(undefined, {skip: 0, limit: 0}, function (data) {
                if (data.data && data.data.length > 0) {
                    $scope.sourceDataList = data.data;
                    $scope.addNewSource(source);
                } else {
                    $rootScope.showMessage('No Source Available!', 'Please add sources.', 'error')
                }
            });
        }
        $scope.addNewSource = function (source) {
            if (!$scope.recon._id && !$scope.recon.id) {
                $http.post('/api/utilities/dummy/get_id', {}, {headers: {"Content-Type": "application/json"}})
                    .then(function (response) {
                    $scope.recon.id = response.data.msg;
                });
            }
            $scope.editingSource = false;
            if (source == undefined) {
                $scope.sourceName = '';
                $scope.gridOptions.columnDefs = [];
                $scope.gridOptions.rowData = [];
                $scope.gridOptions.api.setRowData($scope.gridOptions.rowData);
                $scope.gridOptions.api.setColumnDefs($scope.gridOptions.columnDefs);
            }
            else {
                $scope.editingSource = true;
                $scope.sourceName = source
            }
            $scope.properties = false
            $scope.listSource = false;
            $scope.addSource = true;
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
                        var fileName = file.name
                        //var uploadUrl = '/api/no_auth/utilities/upload';
                        var uploadUrl = '/api/utilities/dummy/upload';
                        $rootScope.openModalPopupOpen()
                        fileUploadService.uploadFileToUrl(file, uploadUrl,
                            {
                                reconId: $scope.recon._id
                            }).then(function (data) {
                            $scope.post = data.msg;
                            var structKey = $scope.secondStructure

                            $scope.updateSourceDetails(source, file)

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
        $scope.currentSourceName = '';
        $scope.loadSourceCols = function (rule, src) {
            $scope.currentSourceName = src;
            angular.forEach($rootScope.flowelements, function (val, key) {
                if (val.title === rule) {
                    if (!val['_filters']) {
                        val['_filters'] = {};
                        val['_filters'][src] = [];
                    }
                }
            });
            var query = {
                'reconName': $scope.recon.reconName,
                'sourceId': src,
                'saveSourceDetails': false
            }
            SourceReferenceService.loadSampleFile('dummy', query, function (data) {
                $scope.sampleData = data;
                $scope.feedDetails = data.feedDetails
            }, function (err) {
                $scope.updateDetails([]);
                $rootScope.showMessage('File', err.msg, 'error')
            });
        }

        //Function load sample file in filter section
        $scope.loadFile = function (val) {
            $scope.closeData = false
            $scope.hidePrev = true
            if (true) {
                var query = {
                    'reconName': $scope.recon.reconName,
                    'sourceId': val, 'saveSourceDetails': false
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
                $scope.addNewSource(val)
            } else {
                $scope.updateDetails($scope.sampleData)
            }
        }
        // Options For selecting excel sheet Name
        $scope.selectSheets = function (source, data) {
            $scope.sheetNames = data['sheetNames']
            $scope.doc = data
            $uibModal.open({
                templateUrl: 'sheetName.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.title = $rootScope.resources.selectSheet
                    $scope.submit = function () {
                        $scope.doc['sheetNames'] = $scope.sheetName
                        $scope.doc['checkFileProperty'] = true
                        $scope.doc['saveSourceDetails'] = data['saveSourceDetails']
                        $scope.doc['secondStructure'] = $scope.secondStructure

                        if ($scope.sheetNames == true) {
                            $scope.sheetNames == 0
                        }
                        SourceReferenceService.saveSourceDetails('dummy', $scope.doc, function (data) {
                            if (data) {
                                // $scope.editTemplate(source)
                                $scope.updateDetails(data)
                            }
                            $uibModalInstance.dismiss('cancel');
                        }, function (err) {
                            console.log(err.msg)
                        })
                    }
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel');
                        $scope.sampleFile = false

                    };
                }
            })
        }

        // confirmation while uploading sample file to upload source Feed Details
        $scope.updateSourceDetails = function (source, file) {
            $scope.sampleFile = true
            $uibModal.open({
                templateUrl: 'app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.deleteMsg = "Do you want to update Source Details?"
                    $scope.deleteTitle = "Source Details"

                    $scope.submit = function () {
                        $scope.saveDetails = true
                        var perColConditions = {
                            'perColConditions': {
                                'reconId': $scope.recon._id
                            }
                        }

                        ReconsService.get(undefined, {'query': perColConditions}, function (data) {
                            if (!angular.isDefined($scope.recon.sources)) {
                                $scope.recon.sources = []
                            }
                            if ($scope.recon.sources.indexOf($scope.source._id) == -1) {
                                $scope.recon.sources.push($scope.source._id)
                            }
                            if (data['total'] == 1) {
                                data = data['data'][0]
                                ReconsService.put(data._id, $scope.recon, function (data) {
                                    $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                                }, function (err) {
                                    $rootScope.showMessage('Save', err.msg, 'error');
                                });
                            }
                            else {
                                ReconsService.post($scope.recon, function (data) {
                                    console.log(data);
                                });
                            }
                        })

                        $uibModalInstance.dismiss('cancel');
                        var query = {}
                        query = {
                            'fileName': file.name,
                            'skipRows': 0,
                            'skipfooter': 0,
                            'reconId': $scope.recon._id,
                            'source_id': source,
                            'saveSourceDetails': $scope.saveDetails,
                            'secondStructure': $scope.secondStructure
                        }

                        SourceReferenceService.saveSourceDetails('dummy', query, function (data) {
                            $rootScope.openModalPopupClose()
                            if (Object.keys(data).indexOf('sheetNames') != -1) {
                                data['saveSourceDetails'] = $scope.saveDetails
                                $scope.selectSheets(source, data)
                            }
                            else {
                                // $scope.editTemplate(source)
                                $scope.updateDetails(data)
                            }
                            $scope.fileUploaded = true;
                            $rootScope.showMessage("Save", $scope.resources.fileUpload, 'success');

                        });
                    }

                    $scope.cancel = function () {
                        $scope.saveDetails = false
                        var query = {}
                        query = {
                            'fileName': file.name,
                            'skipRows': 0,
                            'reconId': $scope.recon._id,
                            'reconProcess': $scope.recon.reconProcess,
                            'source_id': source,
                            'saveSourceDetails': $scope.saveDetails
                        }
                        SourceReferenceService.saveSourceDetails('dummy', query, function (data) {
                            $rootScope.openModalPopupClose()
                            if (Object.keys(data).indexOf('sheetNames') != -1) {
                                data['saveSourceDetails'] = $scope.saveDetails
                                $scope.selectSheets(source, data)
                            }
                            else {
                                $scope.editTemplate(source)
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
        $scope.derivedColumnsList = [];
        $scope.addInitDerivedColumnList = function (data) {
            $scope.derivedColumnsList.push({ newCustomColumn: '', customFilterList:[ {selectedField: '', operation: '+', selectedLastField: '', textSFBox: false, textSLFBox: false}]});
        }

        // Add column processing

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

        $scope.filterConditionsMasterArray = {
            'str': ['notEqual', 'equals', 'startsWith', 'notStartsWith', 'endsWith', 'contains', 'notContains', 'notendswith', 'isin', 'notisin', 'substring'],
            'np.float64': ['>', '<', '>=', '<=', '!=', '==', '/', '-', '*'],
            'np.int64': ['>', '<', '>=', '<=', '!=', '==', '/', '-', '*'],
            'np.datetime64': ['changeFormat', 'formatToDate']
        }


        var stringExpressions = {
            'notEqual': "(df['$colName'].str.strip()!='$colValue')",
            'equals': "(df['$colName'].str.strip()=='$colValue')",
            'startsWith': "(df['$colName'].str.strip().startswith('$colValue'))",
            'notStartsWith': "(~df['$colName'].str.strip().str.startswith('$colValue'))",
            'endsWith': "(df['$colName'].str.strip().endswith('$colValue'))",
            'notEndsWith': "(~df['$colName'].str.strip().endswith('$colValue'))",
            'contains': "(df['$colName'].str.strip().str.contains('$colValue',case=False))",
            'notContains': "(~df['$colName'].str.strip().str.contains('$colValue'))",
            'isin': "(df['$colName'].str.strip().isin('$colValue'))",
            'notisin': "(~df['$colName'].str.strip().isin('$colValue'))"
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

        $scope.saveSourceFilterCond = function (title, src) {
            $scope.customFilters = [];
            angular.forEach($rootScope.flowelements, function (val, key) {
                if (val.title === title) {
                    val['_filters'][src] = [];
                    if ($scope.filterCondExpArray.length > 0) {
                        $scope.customFilters.push($scope.buildCustomExpression())
                        $scope.filterCondExpArray = [{condValue: ''}]
                    }
                    angular.forEach($scope.customFilters, function (value, index) {
                        if ($scope.customFilters.indexOf(value) != -1) {
                            val['_filters'][src].push(value);
                            val.filters = (!val.filters) ? {} : val.filters;
                            val.filters[src] = (!val.filters[src]) ? [] : val.filters[src];
                            val.filters[src].push(value);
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
                'reconId': $scope.recon._id,
                'source_id': $scope.sourceName,
                'filters': fil
            }
            SourceReferenceService.saveFilters('dummy', query, function (data) {
                // if(data.status === 'ok') {
                    console.log(data)
                    $scope.updateFeedDefFilters();
                    $scope.customFilters = []
                    $rootScope.showMessage("Save", "Filters Saved Successfully", 'success');
                // } else {
                //     $rootScope.showMessage(data.msg, 'error');
                // }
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
            console.log($scope.filterType);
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
            // $scope.filterCondArray = $scope.filterConditionsMasterArray[val['selectedField']['dataType']]
        }
        $scope.onChangeOfFilterCond = function (val) {

        }
        $scope.updateDerivedCols = function (filters) {
            if (filters !== undefined & filters !== []) {
                filters = filters.filter(function(e) {return e} );
                $scope.filterlength = filters.length
                if (!angular.isDefined(filters)) {
                    $scope.feedDef.derivedColumns = []
                } else {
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
                else if ($scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.int64' || $scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.float64') {
                    if (['/', '-', '+', '*'].indexOf($scope.filterCondExpArray[i]['selectedCond']) !== -1) {
                        str = ""
                        str += "df" + "['" + $scope.filterCondExpArray[i]['selectedField']['fileColumn'] + "'] = "
                        str += buildCustomNumericCondition($scope.filterCondExpArray[i])
                        return str
                    }
                    else {

                        str += buildCustomNumericCondition($scope.filterCondExpArray[i])
                    }
                }

                else if ($scope.filterCondExpArray[i]['selectedField']['dataType'] == 'np.datetime64') {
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
                return dateExpression[value['selectedCond']].replace('$colName', value['selectedField']['fileColumn']).replace('$colValue', value['condValue']).replace('$colName', value['selectedField']['fileColumn'])
            }
        }


        function buildCustomStringCondition(value) {

            if (value['selectedCond'] == 'isIn' || value['selectedCond'] == 'notIsIn') {
                var condValue = ''
                var condValue = '[' + value['condValue'].replace("^", "'").replace('$', "'").replace(/,/g, "','") + ']'
                return stringExpressions[value['selectedCond']].replace('$colName', value['selectedField']['fileColumn']).replace('$colValue', condValue)
            } else {
                return stringExpressions[value['selectedCond']].replace('$colName', value['selectedField']['fileColumn']).replace('$colValue', value['condValue'] == undefined ? '' : value['condValue'])
            }
        }

        function buildCustomNumericCondition(value) {
            return numbericExpression['condition'].replace('$colName', value['selectedField']['fileColumn']).replace('$operator', value['selectedCond']).replace('$colValue', value['condValue'])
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
                'reconId': $scope.recon._id,
                'source_id': $scope.sourceName,
                'filters': $scope.feedDef.filters,
                'derivedColumns': $scope.derivedColumns,
                'filterModule': $scope.filterModule,
                'filterColumn': $scope.filterColumn,
                'columnName': columnName
            }
            // query['sourceDetails'] = $scope.sourceDetails
            SourceReferenceService.deriveColumns('dummy', query, function (data) {
                if (data) {
                    $scope.columnDefs = []
                    $scope.updateDetails(data)
                    $scope.updateFeedDefFilters()
                }
            })
            $scope.filterModule = ''
            $scope.filterColumn = ''
        }

        $scope.addCustomDeriveColumn = function () {
            var query = {
                'perColConditions': {
                    'reconId': $scope.recon._id,
                    'source': $scope.sourceName
                }
            };
            SourceReferenceService.get(undefined, {'query': query}, function (data) {
                    if (data.data[0].customDerivedColumns && data.data[0].customDerivedColumns.length > 0) {
                        $scope.derivedColumnsList = data.data[0].customDerivedColumns;
                        $scope.openAddCustomDerivedColumn();
                    } else {
                        $scope.addInitDerivedColumnList();
                        $scope.openAddCustomDerivedColumn();
                    }
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                }
            );
        };

        $scope.openAddCustomDerivedColumn = function () {
            $uibModal.open({
                templateUrl: 'addCustomDeriveColumn.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'xl',
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }
                    $scope.saveDerivedColumns = function (derivedColumnsList) {
                       var data = {
                            'reconId': $scope.recon._id,
                            'source_id': $scope.sourceName,
                            customDerivedColumns: derivedColumnsList
                        };
                        SourceReferenceService.deriveConditionColumns('dummy', {data: data}, function (data) {
                                $rootScope.showMessage('Save', data.msg, 'success');
                                $scope.cancel();
                            }, function (err) {
                                $rootScope.showMessage('Save', err.msg, 'error');
                            }
                        );
                    }
                }
            })
        }

        $scope.addDeriveColumn = function () {
            $scope.selectedText = window.getSelection().toString()

            $uibModal.open({
                templateUrl: 'addDeriveColumn.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'lg',
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }

                    $scope.getSourceDetails = function (columnName) {
                        var query = {
                            'perColConditions': {
                                'reconId': $scope.recon._id,
                                'source': $scope.sourceName
                            }
                        };
                        SourceReferenceService.get(undefined, {'query': query}, function (data) {
                                $scope.feedDef = data.data[0];
                                $scope.buildDeriveColumns(columnName, $scope.selectedText)
                            }, function (err) {
                                $rootScope.showMessage('Save', err.msg, 'error');
                            }
                        );
                        $uibModalInstance.dismiss('cancel')

                    }

                }
            })
        };

        document.addEventListener('mouseup', function () {
            console.log(window.getSelection().toString());
        });

        $rootScope.chart = {}

        $scope.sources = []
        $scope.saveSource = function () {
            if ($scope.sources.indexOf($scope.sourceName) == -1 && $scope.sourceName != '') {
                $scope.sources.push($scope.sourceName)
            }
            $scope.addSource = false
            $scope.sourceName = ''
            $scope.listSource = true
        }

// Matching Rule Define section starts
        $scope.addNewMatchRule = function (mode, index) {
            $scope.mode = mode
            $scope.matchRules = {}
            if ($scope.mode == 'Add') {
                if (index == 'selfMatchSource') {
                    $scope.selfMatch = true
                }
                else {
                    $scope.selfMatch = false
                    angular.forEach($scope.sources, function (k, v) {
                        $scope.matchRules[k] = {'matchColumns': [], 'sumColumns': [], 'debitCreditColum': []};
                    });

                }
            }
            if ($scope.mode == 'Edit') {
                $scope.ruleName = $scope.ruleDefined[index]['ruleName']
                $scope.matchRules = $scope.ruleDefined[index]['columns']
            }
            $uibModal.open({
                templateUrl: 'ruleDefine.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: 'md',
                controller: function ($scope, $rootScope, $uibModalInstance, fileUploadService) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }

                    $scope.createRule = function (sourceName) {
                        $scope.matchRules[sourceName] = {'matchColumns': [], 'sumColumns': []};
                    }
                    $scope.saveRule = function (ruleName) {
                        if ($scope.mode == 'Edit') {
                            $scope.ruleDefined[index]['ruleName'] = ruleName;
                            $scope.ruleDefined[index]['columns'] = $scope.matchRules
                        }
                        else {
                            $scope.ruleDefined.push({'ruleName': ruleName, 'columns': $scope.matchRules})

                        }
                        $uibModalInstance.dismiss('cancel')
                    }
                }
            })
        }

        $scope.refreshReconJob = function () {
            var query = {}
            query['reconName'] = $scope.recon.reconName

            ReconDetailsService.getReportDetails('dummy',
                query, function (data) {
                    $scope.reportDetails = data.details;

                    angular.forEach($scope.reportDetails, function (v, k) {
                        $scope.amounts.Matched[v.Source] = ''
                        $scope.amounts.Exception[v.Source] = ''
                        $scope.amounts.Matched[v.Source] = v['Matched Amount'];
                        $scope.amounts.Exception[v.Source] = v['UnMatched Amount'];
                    });

                    $rootScope.openModalPopupClose();
                }, function (err) {
                    $rootScope.openModalPopupClose();
                    $scope.initGrid()
                    $scope.show = false
                    $rootScope.showMessage
                    ($rootScope.resources.message, err.msg, 'warning');
                });
        }


        $scope.pos = {}


        $scope.deleteSource = function (val) {
            $uibModal.open({
                templateUrl: '/app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, ReconsService) {
                    $scope.deleteTitle = $rootScope.resources.confirmation
                    $scope.deleteMsg = $rootScope.resources['deleteReconMsg']

                    $scope.submit = function () {
                        $scope.feedDef = {'filters': []}
                        var index = $scope.sources.indexOf(val)
                        $scope.sources.splice(index, 1)
                        query = {}
                        query['source_id'] = val
                        query['reconId'] = $scope.recon._id
                        SourceReferenceService.deleteSource('dummy', query, function (data) {
                            $uibModalInstance.dismiss('cancel');
                            $rootScope.showMessage('Delete', data, 'success');

                        }, function (err) {
                            $rootScope.showMessage('Delete', err.msg, 'error');
                        })

                        var perColConditions = {
                            'perColConditions': {
                                'reconId': $scope.recon._id
                            }
                        }

                        ReconsService.get(undefined, {'query': perColConditions}, function (data) {
                            console.log(data)
                            $scope.recon.sources = $scope.sources

                            if (data['total'] == 1) {
                                data = data['data'][0]
                                ReconsService.put(data._id, $scope.recon, function (data) {
                                    $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                                }, function (err) {
                                    $rootScope.showMessage('Save', err.msg, 'error');
                                });
                            }
                            else {
                                ReconsService.post($scope.recon, function (data) {
                                    console.log(data);
                                });
                            }


                        })


                    }

                    $scope.cancel = function () {
                        $scope.refreshReconView()
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });

        }


        $scope.deleteRecon = function (val, index) {
            var index = index
            $uibModal.open({
                templateUrl: '/app/components/notifications/confirmation.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, ReconsService) {
                    $scope.deleteTitle = $rootScope.resources.confirmation
                    $scope.deleteMsg = $rootScope.resources['deleteReconMsg']
                    $scope.values = $scope.processRecons[index]

                    $scope.submit = function () {
                        ReconsService.deleteData('dummy', $scope.values, function (data) {
                            $uibModalInstance.dismiss('cancel');
                            $scope.refreshReconView()
                            $scope.processRecons.splice(index, 1)
                            $rootScope.showMessage($rootScope.resources.delete, $rootScope.resources.deleteReconSucc, 'success')
                        }, function (err) {
                            console.log(err)
                        })


                    }

                    $scope.cancel = function () {
                        $scope.refreshReconView()
                        $uibModalInstance.dismiss('cancel');
                    };
                }
            });
            console.log($scope.reconDetails[index])

        }


        $scope.deleteColumns = function (index) {
            $scope.feedDef.feedDetails.splice(index, 1)
        }


        function getID() {
            return (Math.floor(Math.random() * 1000000000)).toString()
        }


        $rootScope.saveFlow = function () {
            var completeRules = []
            var perColConditions = {
                'perColConditions': {
                    'reconId': $scope.recon._id
                }
            }
            var flowdata = {}
            flowdata = {
                'reconId': $scope.recon._id
            }
            angular.forEach($rootScope.flowelements, function (val, key) {
                var tmpObj = {
                    'Id': val['Id'],
                    'title': val['title'],
                    'flowSources': val['flowSources'],
                    'processAllRecords': val['processAllRecords'],
                    'isToleranceMatch': val['isToleranceMatch'],
                    'toleranceValue': val['toleranceValue'],
                    'isBucketMatch': val['isBucketMatch'],
                    'matchDuplicateRecords': val['matchDuplicateRecords'],
                    'bucketside': val['bucketside'],
                    'nodes': $rootScope[val['Id']]['data']['nodes'],
                    'connections': $rootScope[val['Id']]['data']['connections']
                };
                if (val['_filters']) {
                    tmpObj['filters'] = val['_filters'];
                }
                tmpObj['filters'] = val['filters'];
                if (val['dropDuplicates']) {
                    tmpObj['dropDuplicates'] = val['dropDuplicates'];
                }
                completeRules.push(tmpObj)
            })
            flowdata['Rules'] = completeRules
            MatchRuleReferenceService.get(undefined, {'query': perColConditions}, function (data) {
                console.log(data)
                if (data['total'] > 0) {
                    data = data['data'][0]
                    MatchRuleReferenceService.put(data._id, flowdata, function (data) {
                        $rootScope.showMessage('Save', $scope.resources.sourceSave, 'success');
                    }, function (err) {
                        $rootScope.showMessage('Save', err.msg, 'error');
                    });
                }
                else {
                    MatchRuleReferenceService.post(flowdata, function (data) {
                        console.log(data);
                    });
                }
            })
        }


        $scope.resultGridOptions = {
            defaultColDef: {
                // allow every column to be aggregated
                enableValue: true,
                // allow every column to be grouped
                enableRowGroup: true,
                // allow every column to be pivoted
                enablePivot: false
            },

            columnDefs: [],
            enableSorting: true,
            showToolPanel: true,
            rowMultiSelectWithClick: true,
            enableFilter: true,
            rowSelection: 'multiple',
            checkboxSelection: true,
            rowGroupPanelShow: 'always',
            pagination: false,
            enableColResize: true
        };

        $scope.expandSelectedSource = function (source) {
            $scope.columnDefs = []
            $scope.rowData = $scope.sourceData[source]
            angular.forEach($scope.rowData[0], function (v, k) {
                if (k == 'MATCHING_STATUS') {
                    $scope.columnDefs.push({
                        'headerName': k,
                        'field': k,
                        'width': 302,
                        'rowGroupIndex': 0
                    })
                }
                else {
                    $scope.columnDefs.push({
                        'headerName': k,
                        'field': k,
                        'width': 302
                    })
                }
            })
            $scope.resultGridOptions.api.setColumnDefs($scope.columnDefs)
            $scope.resultGridOptions.api.setRowData($scope.rowData)
        }


        $scope.removeRule = function (i) {
            console.log("Removing tab: " + i);

            var perColConditions = {
                'perColConditions': {
                    'reconId': $scope.recon._id
                }
            }
            // MatchRuleReferenceService.removeRule('dummy',query,function(data){
            //     console.log(data)
            // },function(err){
            //     console.log(err)
            // })
            $scope.flowelements.splice(i, 1);
            if ($scope.flowelements.length == 0) {
                MatchRuleReferenceService.get(undefined, {'query': perColConditions}, function (data) {
                    if (data['total'] > 0) {
                        angular.forEach(data['data'], function (k, v) {
                            MatchRuleReferenceService.deleteData(k['_id'], function (data) {
                                console.log(data)
                            }, function (err) {
                                console.log(err)
                            }, function (err) {
                                console.log(err)
                            })
                        })
                    }
                })
            }
        };

        $scope.getChartVariable = function () {
            return $rootScope[$rootScope.activeFlow['Id']]
        }


        $rootScope.setActiveFlow = function (index) {
            angular.forEach($rootScope.flowelements, function (a, b) {
                a['active'] = false
            })
            $rootScope.activeFlow = $rootScope.flowelements[index]
            if (angular.isDefined($rootScope[$rootScope.activeFlow['Id']])) {
            }
            else {
                $rootScope[$rootScope.activeFlow['Id']] = new flowchart.ChartViewModel({});
            }
            $rootScope.flowelements[index]['active'] = true
        }


        $scope.addFilter = function () {
            var filterApplied = $scope.gridOptions.api.getFilterModel();

            $scope.filters.push($scope.buildExpression(filterApplied));

            var fil = []

            angular.forEach($scope.filters, function (value, index) {
                if ($scope.filters.indexOf(value) != -1) {
                    if(value != "df = df[]"){	
                        fil.push(value)	
                    }
                }
            })

            var query = {
                'reconId': $scope.recon.id,
                'source_id': $scope.sourceName,
                'filters': fil
            }
            SourceReferenceService.saveFilters('dummy', query, function (data) {
                $scope.updateFeedDefFilters()
                $scope.filters = []
            })
        };
        $scope.deleteFlowFilter = function (pindex, index, currentSourceName) {
            $scope.flowelements[pindex].filters[currentSourceName].splice(index, 1);
        }
        $scope.saveFlowFilter = function (index, currentSourceName, filter) {
            $scope.flowelements['filters'] = (!$scope.flowelements['filters']) ? {} : $scope.flowelements['filters'];
            $scope.flowelements['filters'][currentSourceName] = (!$scope.flowelements['filters'][currentSourceName]) ?
                [] : $scope.flowelements['filters'][currentSourceName];
            $scope.flowelements['filters'][currentSourceName][index] = filter
        }

        $scope.saveFilter = function (index, template) {
            $scope.feedDef['filters'][index] = template
        }

        $scope.updateFeedDefFilters = function () {
            var perColConditions = {
                'perColConditions': {
                    'reconId': $scope.recon._id,
                    'source': $scope.sourceName
                }
            }


            SourceReferenceService.get(undefined, {'query': perColConditions}, function (data) {
                    $scope.feedDef.filters = data.data[0]['filters'];
                }, function (err) {
                    $rootScope.showMessage('Save', err.msg, 'error');
                }
            );
        }

        $scope.orderFlowElements = function() {
            $uibModal.open({
                templateUrl: 'orderFlowElements.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, SourceReferenceService) {
                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }
                }
            });
        }
        $scope.addEmptyFilter = function(index, val) {
            if (!$rootScope.flowelements[index].filters[val]) {
                $rootScope.flowelements[index].filters[val] = [];
            }
            $rootScope.flowelements[index].filters[val].push('');
        }
        $scope.selectMatchType = function () {
            $uibModal.open({
                templateUrl: 'addflow.html',
                windowClass: 'modal show modalDialogCenter',
                backdrop: 'static',
                backdropClass: 'show',
                scope: $scope,
                keyboard: false,
                size: "md",
                controller: function ($scope, $rootScope, $uibModalInstance, SourceReferenceService) {


                    $scope.cancel = function () {
                        $uibModalInstance.dismiss('cancel')
                    }

                    $scope.addRule = function () {
                        angular.forEach($rootScope.flowelements, function (a, b) {
                            a['active'] = false
                        })
                        var flowSources = []
                        if ($scope.isSelfMatch) {
                            flowSources.push($scope.selfMatchSource)
                            flowSources.push($scope.selfMatchSource)
                        }
                        else {
                            flowSources = $scope.sources
                        }


                        var length = $rootScope.flowelements.length + 1
                        $rootScope.flowelements.push({
                            'reconId': $scope.recon._id,
                            'active': true,
                            'Id': getID(),
                            'title': $scope.ruleName,
                            'flowSources': flowSources,
                            'filters': {}
                        })
                        length = 0

                        console.log($rootScope.flowelements)

                        var perColConditions = {
                            'perColConditions': {
                                'reconId': $scope.recon._id
                            }
                        }
                        SourceReferenceService.get(undefined, {'query': perColConditions, 'limit': 100, 'skip': 0}, function (data) {
                            $scope.sourceDict = {};
                            angular.forEach(data.data, function (key, val) {
                                if (Object.keys($scope.sourceDict).indexOf(key._id) == -1) {
                                    $scope.sourceDict[key._id] = []
                                }
                                angular.forEach(key.feedDetails, function (colkey) {
                                    if ($scope.sourceDict[key._id].indexOf(colkey.fileColumn) == -1 && colkey.required) {
                                        $scope.sourceDict[key._id].push(colkey.fileColumn);
                                    }
                                })
                                angular.forEach(key.derivedColumns, function (v, k) {
                                    $scope.sourceDict[key._id].push(v)
                                })
                                $scope.sourceDict[key._id].push(key.struct)


                            })
                            $scope.sourceCols = {};
                            var _x = 0
                            var _y = 0
                            var newNodeDataModel = []
                            var sourceData = []
                            if ($scope.isSelfMatch) {
                                angular.forEach(data.data, function (v, k) {
                                    if ($scope.selfMatchSource == v['_id']) {
                                        sourceData.push(v)
                                        sourceData.push(v)
                                    }
                                })
                            }

                                angular.forEach(flowSources, function (source, index) {
                                    if (_x == 0) {
                                        _x = _x + 100
                                    }
                                    else {
                                        _x = _x + 400
                                        _y = 0
                                    }
                                    $scope.sourceCols[source] = []

                                    angular.forEach($scope.sourceDict[source], function (col, key) {
                                        _y = _y + 50
                                        var newModel = {
                                            "outputConnectors": [
                                                {
                                                    "name": "1"
                                                }
                                            ],
                                            "name": col,
                                            "color": getRandomColor(),
                                            "inputConnectors": [
                                                {
                                                    "name": "X"
                                                }
                                            ],
                                            "className": source,
                                            "width": 150,
                                            "y": _y,
                                            "x": _x,
                                            "type": "val.fileColumn",
                                            "id": getID()
                                        }

                                        newNodeDataModel.push(newModel)
                                        $scope.sourceCols[source].push(col);
                                        $scope.matchColumns[source] = [];
                                        $scope.sumColumns[source] = [];
                                        //
                                        // angular.forEach(v.derivedColumns, function (val, key) {
                                        //     if ($scope.sourceCols[source].indexOf(val) == -1) {
                                        //
                                        //
                                        //         _y = _y + 50
                                        //         var newModel = {
                                        //             "outputConnectors": [
                                        //                 {
                                        //                     "name": "1"
                                        //                 }
                                        //             ],
                                        //             "name": val,
                                        //             "color": getRandomColor(),
                                        //             "inputConnectors": [
                                        //                 {
                                        //                     "name": "X"
                                        //                 }
                                        //             ],
                                        //             "className": source,
                                        //             "width": 150,
                                        //             "y": _y,
                                        //             "x": _x,
                                        //             "type": "val.fileColumn",
                                        //             "id": getID()
                                        //         }
                                        //
                                        //         newNodeDataModel.push(newModel)
                                        //         $scope.sourceCols[source].push(val)
                                        //         // $scope.matchColumns[source] = [];
                                        //         // $scope.sumColumns[source] = [];
                                        //     }
                                        // })

                                        $rootScope.activeFlow = $rootScope.flowelements[$rootScope.flowelements.length - 1]
                                        $rootScope[$rootScope.activeFlow['Id']] = new flowchart.ChartViewModel({});
                                        angular.forEach(newNodeDataModel, function (v, k) {
                                            $rootScope[$rootScope.activeFlow['Id']].addNode(v);

                                        })

                                        $scope.getChartVariable = function () {
                                            return $rootScope[$rootScope.activeFlow['Id']]
                                        }


                                        // $scope.filters[v.source] = v.filters;

                                    })

                                })


                        });

                        $uibModalInstance.dismiss('cancel')

                    }
                }
            });
        }

    }]);

