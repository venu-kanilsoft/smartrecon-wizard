'use strict';
var app = angular.module("nextGen");
app.controller("reconReportsController", ["$scope", "$route", "$location", "$timeout", "$uibModal", "$rootScope","fileUploadService","ReconsService","SourceDataService","ReportDataService",
    function ($scope, $route, $location, $timeout, $uibModal, $rootScope, fileUploadService, ReconsService, SourceDataService,ReportDataService) {

        $rootScope.reconProcessees = [{
            name: 'UPI RECON', reports: [{reconProcess: 'UPI RECON TTUM', url: '/app/files/TTUM_010919.csv'},
                {reconProcess: 'SETTLEMENT REPORTS', 'url': '/app/files/DSRReport_010919.csv'}]
        }];
        
        $scope.feedDef = {'filters': [], matchCriteria: []}
        $scope.source = {};
        $scope.sourceName = '';
        $scope.template = true;
        $scope.items = [{"sheetName":'sheet'}];
        $scope.datas = [{'sheet':[{}]}];
        $scope.temp = true;
        $scope.source.sheetData = [];
        $scope.sheetData = [{}];
        $scope.editreconDetails = {};
        $scope.reconEdit = '';
        $scope.sheetName = '';
        $scope.sheetInput = [];
        $scope.output = '';
        $scope.recon = false;
        $scope.report = [{}];
        $scope.editBaseVar = [];


        $scope.addFeedDefFilters = function (items) {
        if(!items.filters){
            items.filters = [];
        }
        items.filters.push({});
        }
        $scope.addFeedDefFiltersedit = function (items) {
            if(!items.filters){
                items.filters = [];
            }
            items.filters.push('');
            }

        $scope.include = function(i) {  
        $scope.datas.push({"sheet":[{}]});
        }     
        $scope.delete = function(i){
            // $scope.items.pop({});
            $scope.datas.splice(i,1)
            // $scope.count--;
            // $scope.sheeData.pop();
            // console.log($scope.count);
         }   

        $scope.add = function(i,key){
        // $scope.items.push({});
        // if($scope.datas[i]!=undefined && $scope.datas[i]["sheet"]){
            $scope.datas[key]["sheet"].push({});
        }
        
  $scope.del =  function(i,key){
    // $scope.datas[0]["sheet"].indexOf()
    if($scope.datas[key]["sheet"].length > 0){
        if(key == 0 && i == 0){
           return false;
        }
        else {
            if(i==0){
                $scope.datas[key]["sheet"].splice(i,1)
                $scope.delete(key)
            }else{
                $scope.datas[key]["sheet"].splice(i,1)
            }
           
           
        }
    }
      console.log(i,"iiiii")
    console.log("datas",$scope.datas)
  }
        $scope.createRecon = function(){
        $scope.recon = true;
        }
        $scope.closecreateRecon = function(){
            $scope.recon = false;
            $scope.template = true;
            $scope.temp = true;
            $scope.output = '';$scope.records = '';$scope.recordMatch = '';$scope.source.reconName='';
        }

        $scope.hide = function(){
            if($scope.datas.length == 0){
                $scope.datas.push({"sheet":[{}]});
            }
            $scope.template = false;
            $scope.temp = false;
        }

        
        $scope.recons = function(){
            ReconsService.get(undefined, {'skip': 0, 'limit': 100}, function (data) {
                $scope.reconDetails = data['data'];
             }),
             ReportDataService.get(undefined, {'skip': 0, 'limit': 100}, function (data) {
                $scope.reportDetails = data['data'];
             });          
        }
        $scope.updateRecon = function(){
            ReportDataService.put($scope.recon.reconId, function (data) {
                $scope.reportData = data['data'];
             });
        }
        $scope.reconSelect =function(){
            // alert(1);
            $scope.reconEdit = null;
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
        $scope.editRecon = function(index){
            $scope.edit = true;
            $scope.editBaseVar
            for(let i=0;i<$scope.reportDetails[index].sheetData.length;i++){
                let obj = {};
                
               obj.sheetName = Object.keys($scope.reportDetails[index].sheetData[i])[0];
               obj.sheetData = Object.values($scope.reportDetails[index].sheetData[i])[0];
               $scope.editBaseVar.push(obj);
            }
            console.log( $scope.editBaseVar);

            //  $scope.recon = true;
            $scope.reportDetails[index];
            ////debugger
             $scope.recon = $scope.reportDetails[index];
            $scope.reconEdit = $scope.reportDetails[index].reconName;
            $scope.recordMatch = $scope.reportDetails[index].recordMatch;
            $scope.output = $scope.reportDetails[index].outPut;
            $scope.sheetName = Object.keys($scope.reportDetails[index].sheetData[0])[0]
            $scope.sheetInput = Object.values($scope.reportDetails[index].sheetData[0])[0]
            //  debugger;

            
             //$scope.datas[i]["sheet"].push({})
        }
        $scope.reconSelect =function(){
            // alert(1);
            $scope.reconEdit = null;
        }
        $scope.editAdd = function(index){
            // if($scope.datas[i]!=undefined && $scope.datas[i]["sheet"])
            $scope.sheetInput.push({});
        }


         $scope.saveSourceData = function() {

            $scope.source.reconId = $scope.recon.reconId;
            $scope.source.recordMatch = $scope.records;
            $scope.source.reconName = $scope.recon.reconName;
            $scope.source.outPut= $scope.output;
            let temp = [];
            let data = [...$scope.datas];
            for(let i=0;i<data.length;i++){
                let obj = {};
                //  obj.sheet = "sheet"+(i+1);
                // temp.push(obj);
                // console.log(obj);
                let arr = data[i].sheet;
                obj[data[i].sheetInput] = arr;
                 console.log(data[i]);
                 for(let j = 0; j<=arr.length-1;j++){
                    angular.forEach(arr[j].filters,function(value,key){
                        arr[j].filters[key] = value.filters 
                    })
                 }
                 temp.push(obj);    
            }
            $scope.source.sheetData = temp;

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
            $rootScope.openModalPopupOpen();
            if ($scope.source._id) {
                ReportDataService.put($scope.source._id, $scope.source, function (data) {
                    $rootScope.openModalPopupClose();
                    $scope.addSourceData();
                    $scope.source = {};
                    $scope.datas = [];
                    $scope.output = '';$scope.records = '';$scope.recordMatch = '';$scope.source.reconName='';
                    setTimeout(function () {
                        $scope.getSourceData();
                    }, 1000);
                });
            } else {
                ReportDataService.post($scope.source, function (data) {
                    console.log(data);
                    console.log($scope.source);
                    $rootScope.openModalPopupClose();
                    $scope.addSourceData();
                    $scope.source = {};
                    $scope.datas = [];
                    $scope.output = '';$scope.records = '';$scope.recordMatch = '';$scope.source.reconName='';
                    // setTimeout(function () { $scope.getSourceData();
                    // }, 1000);
                });
            }
        }
         $scope.addSourceData = function() {
            if($scope.addEdit){
                $scope.source = {};
            }
            $scope.addEdit = !$scope.addEdit;
        }
        $scope.FileLoad =  function(sourceName){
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
                        fileUploadService.uploadFileToUrl(file, uploadUrl, {TEMPLATE: $scope.recon.reconId}).then(function (data) {
                            $scope.source.fileId = data.msg;
                            $scope.source.fileName = fileName;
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
    $scope.closeeditrecon = function(){
        window.history.back();
    }
    }]);