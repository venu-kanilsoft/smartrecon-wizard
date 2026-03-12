import flask
import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")
from zipfile import ZipFile
import re
import os
import sys
import bson
import uuid
import json
import copy
import glob
import errno
import shutil
import random
import config
import zipfile
import inspect
import pymongo
import Matcher
import pyodbc
import prerecon
import traceback
import datetime
import Utilities
import collections
import numpy as np
import pandas as pd
import customscripts
import itertools
import pysftp
from elasticsearch import helpers
from string import Template
from dateutil.relativedelta import relativedelta
import mailApi
from jinja2 import Environment, FileSystemLoader, select_autoescape,Template
# sys.path.append('/opt/ngerecon/smartrecon/ereconflask/reconmanagement')
# import sendgridApi
# import credentials
# import reconmanager

mongohost = hashframe.config.get('mongoHost')
dbName = hashframe.config.get('dbName')
basepath = hashframe.config.get('basepath')

cnopts = pysftp.CnOpts()
cnopts.hostkeys = None

class FlowElement:
    def __init__(self):
        self.type = None
        self.name = None
        self.properties = {}
        self.id = uuid.uuid4().hex
        self.mclient = pymongo.MongoClient(mongohost)[dbName]

    def run(self, payload, debug):
        pass


class FlowRunner:
    def __init__(self, flow, debug=False):
        self.name = None
        self.elements = flow
        # self.lookup = {k['id']: k for k in self.elements}
        self.classMap = dict()
        self.debug = debug
        self.debugpath = ''
        classes = self.FindAllSubclasses(FlowElement)
        for x in classes:
            self.classMap[x[1]] = x[0]
        self.result = None
        self.debugoutput = {}
        self.mclient = pymongo.MongoClient(mongohost)[dbName]

    def renderTemplate(self,filename, data):
        with open(filename, 'r') as f:
            html_string = f.read()
        j2_template = Template(html_string)
        body=j2_template.render(data)
        return body

    def FindAllSubclasses(self, classType):
        subclasses = []
        callers_module = sys._getframe(1).f_globals['__name__']
        classes = inspect.getmembers(sys.modules[callers_module], inspect.isclass)
        for name, obj in classes:
            if (obj is not classType) and (classType in inspect.getmro(obj)):
                subclasses.append((obj, name))
        return subclasses

    def run(self, payload=None):
        if payload is None:
            payload = dict()

        if len(self.elements) > 0:
            if self.debug:
                self.debugpath = hashframe.config.get('mftpath') + 'DEBUG' + '/' + uuid.uuid4().hex + '/'
                os.makedirs(self.debugpath)
                #print("-" * 60)
                #print("DEBUG PATH:%s" % self.debugpath)
                #print("-" * 60)

            count = 0
            for x in self.elements:
                count += 1
                klass = self.classMap[x["type"]]
                instance = klass()
                instance.debugpath = self.debugpath
                instance.elementId = x.get('id', str(count))
                instance.properties = x.get("properties", {})
                instance.nodeId = x.get("nodeId", str(count))
                instance.name = instance.properties.get("name", str(x["type"]) + str(count))

                if not payload.get('wizard', False):
                    # jobcompleted = "{0:.0f}%".format((float(count) / len(self.elements)) * 100)
                    mClient = self.mclient['recon_execution_details_log']
                    if count == 1:
                        execId = instance.properties.get('executionId', '')
                        stmtDate = instance.properties.get("statementDate", "")
                        reconName = instance.properties.get('reconName', '')
                        createdBy = instance.properties.get('createdBy', '')
                        reconProcess = instance.properties.get('reconProcess', '')
                        if type(stmtDate) == str:
                            stmtDate = datetime.datetime.strptime(stmtDate, '%d-%b-%Y')
                        recon_id = instance.properties.get('reconId', '')
                        mClient.insert(
                            {"statementDate": stmtDate, "jobStatus": 'Running', "errorMsg": '',
                             "reconName": reconName, "reconProcess": reconProcess, "reconId": recon_id,
                             "reconExecutionId": execId, "stmtDate": int(stmtDate.timestamp()),
                             "executionDateTime": datetime.datetime.now().strftime('%s')})

                # Running the Flow Element
                instance.run(payload, self.debug)

                name = instance.name
                if not name:
                    name = "NoName"
                name += "@" + instance.type + str(count)
                # self.debugoutput[name] = copy.deepcopy(payload)
                if 'error' in payload:
                    print("-" * 30)
                    print("ERROR:%s" % payload['error'])
                    print("Error in stage" + str(x))
                    print("-" * 30)
                    break

        if not payload.get('wizard', False):
            status = 'Failed' if 'error' in payload.keys() else "Success"
            self.result = payload
            if "ignoredb" not in self.elements[0].get("properties", {}):
                self.updateJobStatus(status=status, payload=payload)

        status = False if 'error' in payload.keys() else True
        msg = 'Success'
        if payload.get('error', ''):
            msg = payload['error'].get('exception', '')
        return status, msg

    def updateJobStatus(self, status='Success', payload={}):
        errorMsg = ''

        if status == 'Failed':
            for error in payload['error'].get('traceback', '').split('\\n'):
                logger.info(error)
            errorMsg = payload['error'].get('exception', 'Error Running Job, Contact Admin.')
            logger.info('Exception Message : %s' % errorMsg)

        doc = self.mclient['recon_execution_details_log'].find_one(
            {"reconId": payload['reconId'], "jobStatus": "Running"}, sort=[('reconExecutionId', -1)])

        if doc:
            self.mclient['recon_execution_details_log'].update(
                {"reconId": payload['reconId'], "reconExecutionId": doc['reconExecutionId']},
                {'$set': {"jobStatus": status, 'errorMsg': errorMsg}})
            info={
                    "reconName" : payload["reconName"],
                    "reconId":payload['reconId'],
                    "exeId":payload['reconExecutionId'],
                    "stmtDate":payload['statementDate'].strftime('%Y%m%d'),
                    "errorMsg":errorMsg
                }
            # if errorMsg: 
                # body = self.renderTemplate('IDFC_mail_templates/reconFailedMail.html',info)
                # mailsettings,notification_method = reconmanager.Recons().get_mail_settings(payload['reconId'])
                # users = 'santoshkumar.s@algofusiontech.com'
                # if notification_method == 'sendgrid':
                #     status, resp = sendgridApi.sendemail(payload['reconName'] + ' execution failed', body,users,isHtml=True,mailsettings= mailsettings)
                # else:
                #     (st,msg)=mailApi.sendemail(payload['reconName'] + ' execution failed', body, users, isHtml=True,mailsettings= mailsettings)


class Initializer(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "Initializer"
        self.properties = dict(statementDate="", basePath="", outputPath="", recontype="", compressionType="", reconId="")

    def run(self, payload, debug):
        try:
            payload['summarybeforefilter']=[]
            stmtDate = self.properties.get("statementDate", "")
            if type(stmtDate) == str:
                stmtDate = datetime.datetime.strptime(self.properties.get("statementDate", ""), '%d-%b-%Y')
            stmtDateFormat = stmtDate.strftime('%d%m%Y')
            compressionType = self.properties.get('compressionType', '') or ''
            baseDir = self.properties.get('basePath', '')
            if not baseDir:
                baseDir = '' # TODO: get from engine properties for IDFC

            recon_id = self.properties.get('reconId', '')
            payload['source_wise_mapped_cols'] = {}
            payload['statementDate'] = stmtDate
            payload['reconId'] = recon_id
            payload['createdBy'] = self.properties.get('createdBy', '')
            payload['reconName'] = self.properties.get('reconName', '')
            payload['reconProcess'] = self.properties.get('reconProcess', '')
            payload['reconExecutionId'] = self.properties.get('executionId', '')
            payload['reconExecutionTime'] = int(datetime.datetime.now().strftime('%s'))
            payload['dropColumns'] = []
            payload['summaryColumns'] = {}
            payload['glColumns'] = {}
            payload['OPENING_BALANCE'] = {}
            payload['CLOSING_BALANCE'] = {}
            payload['glCrDrColumns'] = {}
            payload['glCurrColumns'] = {}
            payload['glNameColumns'] = {}
            mClient = self.mclient['recon_execution_details_log']
            if not payload.get('wizard', False):
                if self.properties.get('incremental', False):
                    payload['incremental'] = True

                if mClient.find_one({"statementDate": stmtDate, "jobStatus": "Success", "reconId": payload['reconId']}):
                    payload['error'] = dict(elementName="Initializer", type="critical",
                                            exception="Statement date already exists :%s" % stmtDate.strftime(
                                                '%d-%m-%Y'))
                    return

            if compressionType != "":
                extract_path = os.path.join(baseDir, self.properties.get('reconName', ''), stmtDate.strftime('%d%m%Y'))
                # take upload file name from user / default to statement date
                uploadFileName = self.properties['uploadFileName'] if self.properties.get('uploadFileName',
                                                                                          '') else stmtDateFormat + '.' + compressionType
                source_path = os.path.join(baseDir, *[self.properties.get('reconName', ''), uploadFileName])
                if not os.path.exists(source_path):
                    os.mkdir(source_path)
                if os.path.isfile(source_path):
                    extractFile = zipfile.ZipFile(source_path, mode='a')
                    if not os.path.exists(os.path.join(extract_path)):
                        os.mkdir(extract_path)

                    # check for old files in the uploaded path from previous jobs, remove & over-write
                    # TODO, how to handle the same on incremental run.
                    if os.listdir(extract_path) != [] and not payload.get('incremental', False):
                        shutil.rmtree(extract_path)

                    extractFile.extractall(extract_path)

                payload['source_path'] = extract_path
                output_path = self.properties.get('outputPath', '') or os.path.join(extract_path, 'OUTPUT')

                if not os.path.exists(output_path):
                    os.mkdir(output_path)

                payload['output_path'] = output_path
            else:
                payload['source_path'] = baseDir

            # check for previous execution for carry forward
            execution_doc = None
            if not "ignoredb" in self.properties:
                execution_doc = mClient.find_one(
                    {"reconId": payload['reconId'], "jobStatus": "Success"}, sort=[('reconExecutionId', -1)])
            if execution_doc:
                payload['prevStmtDate'] = execution_doc['statementDate'].strftime('%d%m%Y')
        except Exception as e:
            payload['error'] = dict(elementName="Initializer", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class PreLoader(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "DataLoader"
        self.properties = dict(loadType="", source="", feedPattern="", feedParams=dict(), feedFilters=[],
                               resultkey="dataframe")

    def run(self, payload, debug):
        try:
            feed_factory = prerecon.FeedLoaderFactory()
            findFiles = prerecon.FindFiles(payload['statementDate'])

            # load structure for the sources
            structures = self.mclient['sourceReference'].count({"reconId": payload['reconId']})
            if structures == 0:
                return

            sourceList = []
            source_wise_mapped_cols = {}
            source_wise_feed_format = {}
            base_path = payload.get('source_path', '')
            resultkey = self.properties['resultkey']

            feedpath = ''
            # query = {"source": self.properties['source']}
            query = {"_id": bson.ObjectId(self.properties['source'])}
            if 'sourceType' in self.properties:
                query['sourceType'] = self.properties['sourceType']
                feedpath = os.path.join(base_path, 'masterdata', self.properties['source'].replace(' ', '_'))
                query['master_id'] =  self.properties['source']
                # del query['source']
                del query['_id']
            else:
                query['reconId'] = payload['reconId']

            # payload adding reconid and name map
            if 'sourceIdNameMap' not in payload:
                payload['sourceIdNameMap'] = {}

            struct = self.mclient['sourceReference'].find_one(query)
            if struct['source'] not in sourceList and not struct.get('referenceSource'):
                payload['sourceIdNameMap'][resultkey] = struct['source']
                struct['source'] = resultkey
                sourceList.append(struct['source'])

            # reconName = struct.get('reconName', '')
            # reconProcess = struct.get('reconProcess', '')

            if not feedpath:
                if payload.get('wizard', False):
                    feedpath = os.path.join(base_path, 'sources', str(struct['sourceId']))
                else:
                    if struct.get('folderName', ''):
                        feedpath = os.path.join(base_path, 'sources', struct.get('folderName', ''))
                    else:
                        feedpath = os.path.join(base_path, 'sources')

            inst_files = findFiles.findFiles(feedPath=feedpath,
                                             fpattern=struct.get('filePattern', ''),
                                             raiseError=struct.get('raiseError', False))

            # Use to move files to processed folder on incremental loading
            if 'filesLoaded' not in payload:
                payload['filesLoaded'] = []
            for filename in inst_files:
                if 'masterdata' not in filename:
                    payload['filesLoaded'].extend(inst_files)

            feed_params = dict(payload=payload)
            feed_def = pd.DataFrame(struct['feedDetails']).fillna('')
            # Filtering out only columns of this data source
            if 'source' in feed_def.columns.to_list():
                feed_def = feed_def[feed_def['source'].str.strip() != 'masterData']
            if 'sourceType' in self.properties and self.properties['sourceType'].lower() == 'masterdata':
                feed_def['required'] = True
            required_fields = feed_def[feed_def['required'].replace('', False)]
            required_fields['position'] = required_fields['position'].astype(np.int64) - 1
            feed_params['feedformat'] = required_fields

            # feed_params (skip header, footer, etc defined in config)
            feedparams = hashframe.config.get('feed_params')
            for param in feedparams.get(struct.get('loadType', ''), []):
                if struct.get(param):
                    feed_params[param] = struct.get(param)
                else:
                    pass

            # SFMS Multisheet loader to use the columnNames to compute skip header & footer
            feed_params['columnNames'] = feed_params.get('columnNames', ','.join(feed_def['fileColumn']))

            if struct['source'] not in source_wise_feed_format.keys():
                source_wise_feed_format[struct['source']] = feed_params['feedformat'].copy()

            # checking if any data extraction is there
            if struct.get('filterMergeData'):
                extractfilter = []
                extractdata = struct['filterMergeData']
                for row in extractdata:
                    fd = row['filterData']
                    for column in fd:
                        if 'filter' in column or 'condition' in column:
                            extractfilter.append(column)
                feed_params['dataextract'] = extractfilter

            # checking if header columns need to be set
            if 'headerColumns' in struct and struct['headerColumns']:
                feed_params['headerColumns'] = struct['headerColumns']
            print(struct)
            
            feed_params['startdata'] = struct.get('startdata', '')
            feed_params['enddata'] = struct.get('enddata', '')
            feed_params['structureid']=struct.get('structureid','')
            feed_params['structureFileName']=struct.get('structureFileName','')
            feed_params['typeoftransaction'] = struct.get('typeoftransaction','')
            feed_params['headerkey'] = struct.get('headerkey','')
            feed_params['footerkey'] = struct.get('footerkey','')
            feed_params['merge'] = struct.get('merge','')
            feed_params['filetype']=struct.get('filetype','')
            feed_params['skiprows']=struct.get('skiprows','')
            if struct.get('fileMergeData'):
                filefilter = []
                for fmd in struct['fileMergeData']:
                    fd = fmd['filterData']
                    for column in fd:
                        filefilter.append(column)
                feed_params['filenamedataextract'] = filefilter
            inst = feed_factory.getInstance(struct.get('loadType', '')).loadFile(inst_files, feed_params)
            
            # checking if need to merge any data from master source
            if 'masterMergeData' in struct:
                masterMergeData = struct['masterMergeData']
                for mmd in masterMergeData:
                    mastersource = mmd['source']
                    masterdata = payload[mastersource]
                    merge = mmd['merge']
                    join = mmd['join']
                    left_on = []
                    right_on = []
                    for m in merge:
                        left_on.append(m['source'])
                        right_on.append(m['master'])
                    rightcols = right_on + join
                    rightcols = list(dict.fromkeys(rightcols))
                    masterdata = masterdata[rightcols]
                    # if (struct['source'] =='60b5c1c623703e76c0388e84')| (struct['source']=='60b5c1ba23703e76c0388e83')|(struct['source']=='60b5d45f23703e775c451fc8')|(struct['source']=='60b5d45723703e775c451fc7')|(struct['source']=='60a763a85bedb600157d6708'):
                    if (struct['source'] == '60d079dc983d2e00189c9467') | (struct['source'] == '60d079e3983d2e00189c9468') | (struct['source'] == '60ed3211675d75001808a1f5'):
                        inst['Account copy'] = inst['Account']
                        inst.loc[inst['H/D'] == 'H', 'Account'] = inst['Branch']
                        inst.loc[inst['H/D'] == 'H', 'Branch'] = inst['Account copy']
                        inst['Account'] = inst['Account'].str.lstrip('0')
                        del inst['Account copy']
                    if (payload['reconProcess'] == 'CBS_Control_Account_Process') | (payload['reconProcess']=='Trade_Process'):
                        if 'Account' in inst.columns:
                            inst['Account']=inst['Account'].str.lstrip('0')
                        if 'Account Number' in inst.columns:
                            inst['Account Number']=inst['Account Number'].str.lstrip('0')

                    inst = inst.merge(masterdata, left_on=left_on, right_on=right_on, how='left')
            
            uniqcols = [doc['mappedColumn'] for doc in struct.get('mappedColumns', [])]
            uniqcols = set(inst.columns.tolist()).intersection(uniqcols)
            idxlist = []
            for col in uniqcols:
                idxlist.append(inst[col])

            # rename feed columns with mapped columns --> {"src_col" : "ref_col"}
            mapped_cols = {col['mappedColumn']: col['keyCols'] for col in struct.get('mappedColumns', [])}
            if struct['source'] not in source_wise_mapped_cols.keys():
                source_wise_mapped_cols[struct['source']] = mapped_cols
            inst.rename(columns=mapped_cols, inplace=True)

            # payload['summaryColumns'].update({struct['source']: {'aggrCols': [x['keyCols'] for x in
            #                                                                   struct.get('mappedColumns', []) if
            #                                                                   x['DataType'] == 'float']}})
            payload['summaryColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "DC_AMOUNT"]}})

            payload['glColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "GL_NUMBER"]}})
            
            payload['glCurrColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "CURRENCY"]}})
            
            payload['glNameColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "GL_NAME"]}})

            payload['glCrDrColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "Dr/Cr"]}})
            
            payload['glCrDrColumns'].update(
                {payload['sourceIdNameMap'][resultkey]: {'aggrCols': [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "Dr/Cr Ind"]}})
            
            payload['CLOSING_BALANCE'].update(
                {payload['sourceIdNameMap'][resultkey]: [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "CLOSING_BALANCE"]})
            
            payload['OPENING_BALANCE'].update(
                {payload['sourceIdNameMap'][resultkey]: [x['fileColumn'].strip() for x in struct.get('feedDetails', [])
                                                                      if x['UIDisplayName'] == "OPENING_BALANCE"]})

            recon_meta_info = self.mclient['reconMetaInfo'].find_one({"reconName": payload['reconName']})
            # source_meta_info = recon_meta_info.get(struct['source'], {}) if recon_meta_info else {}

            inst['SOURCE'] = struct['source']
            inst['STATEMENT_DATE'] = int(payload['statementDate'].timestamp()) * 1000
            inst['CREATED_DATE'] = int(datetime.datetime.now().timestamp()) * 1000
            # inst['CREATED_BY'] = 'SYSTEM'
            inst['CREATED_BY'] = payload['createdBy']
            inst['Ops Remarks']=''
            inst['Recon Remarks']=''
            inst['LINK_ID'] = inst.apply(lambda x: str(uuid.uuid4().int & (1 << 64) - 1), axis=1)
            
            if struct['source'] in payload.keys():
                #tmp_df = pd.concat([payload[struct['source']], inst], join_axes=[inst.columns])
                tmp_df = pd.concat([payload[struct['source']], inst])
                tmp_df['System_Idx'] = tmp_df[tmp_df.columns[0]].apply(
                    lambda x: str(uuid.uuid4().int & (1 << 64) - 1))
                payload[struct['source']] = tmp_df
            else:
                tmp_df = inst.reset_index(drop=True)
                tmp_df['System_Idx'] = tmp_df[tmp_df.columns[0]].apply(
                    lambda x: str(uuid.uuid4().int & (1 << 64) - 1))
                payload[struct['source']] = tmp_df

            if payload['reconName']:
                lenofsource=len(payload[struct['source']])
                lis=list(payload.keys())[-1]
                payload['summarybeforefilter'].append({lis :len(payload[lis])})
                
                #exit()
                #lensource={payload[struct['source']]:lenofsource}
                #print(lensource)
                #payload['']=lenofsource
                #eval('print(payload[struct["source"]])')
                #print(payload)
                #exit()
                #self.mclient['Beforefilter'].insert_one({"reconName": payload['reconName'],})
                
            

        except Exception as e:
            payload['error'] = dict(elementName="PreLoader", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class FilterExecutor(FlowElement):
    def __init__(self):
        self.type = "FilterExecutor"
        self.name = "FilterExecutor"
        self.properties = dict(source=None, filter='')

    def run(self, payload, debug):
        util = Utilities.Utilities()
        try:
            # Loading the source data
            data = util.getValues(payload, self.properties['source'], sep='.').reset_index(drop=True)
            fil = self.properties.get('filter', []).strip()
            fil = [fil]
            inst = prerecon.FilterExecutor().run(data, fil, payload=payload)

            # Pushing filtered output into payload results key
            util.setValues(payload, self.properties['resultkey'], set_value=inst)
        except Exception as e:
            payload['error'] = dict(elementName="FilterExecutor", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())
                                    

class LoadCarryFwd(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "LoadCarryForward"
        self.name = "LoadCarryForward"
        self.properties = dict(source=None, filter='')
    
    def run(self, payload, debug):
        try:
            source_wise_mapped_cols = {}
            source_wise_feed_format = {}
            recon_meta_info = self.mclient['reconMetaInfo'].find_one({"reconName": payload['reconName']})
            # rename feed columns with mapped columns --> {"src_col" : "ref_col"}
            # mapped_cols = {col['mappedColumn']: col['keyCols'] for col in struct.get('mappedColumns', [])}
            # if struct['source'] not in source_wise_mapped_cols.keys():
            #     source_wise_mapped_cols[struct['source']] = mapped_cols
            # inst.rename(columns=mapped_cols, inplace=True)
            # Do not load carry forward for wizard
            # print ("**"*100)
            # print ([self.properties['source']])
            if not payload.get('wizard', False):
                self.loadSourceWiseCfwd(payload, [self.properties['source']], recon_meta_info, source_wise_mapped_cols)
        except Exception as e:
            payload['error'] = dict(elementName="LoadCarryForward", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())
    
    def load_cf_records(self, source, inst, payload):
        print ("came inside")
        if 'prevStmtDate' in payload.keys():
            #print (payload.keys())
            self.properties['sourceName'] = source
            cfInst = prerecon.FeedLoaderFactory().getInstance('CarryForward')
            self.properties['dtypes'] = {col: inst[col].dtype.type for col in inst.columns}
            cfData = cfInst.loadFile([], {"payload": payload, "properties": self.properties})
            logger.info('-------------------------------------------------')
            logger.info('Total Carry Forward records :%s ' % len(cfData))
            # set index on cfData to retain derived columns if any exists.
            if not cfData.empty:
                cfData['CARRY_FORWARD'] = 'Y'
                if 'LINK_ID' in cfData.columns:
                    cfData['LINK_ID'] = cfData['LINK_ID'].astype(str)
                # inst = pd.concat([inst, cfData], join_axes=[cfData.columns]).reset_index(drop=True)
                inst = pd.concat([inst, cfData]).reset_index(drop=True)
                inst['CARRY_FORWARD'] = inst['CARRY_FORWARD'].fillna(value='N')
            else:
                inst['CARRY_FORWARD'] = 'N'
        else:
            inst['CARRY_FORWARD'] = 'N'
        return inst

    def loadSourceWiseCfwd(self, payload, sourceList, metaInfo, mapped_cols):
        util = Utilities.Utilities()
        timenow = datetime.datetime.now()
        for source in sourceList:
            source_meta_info = metaInfo.get(source, {}) if metaInfo else {}

            if source_meta_info.get('disableCarryForward', False):
                inst = payload[source]
                logger.info("Carry forward disabled for source %s" % source)
            else:
                #print (payload.keys())
                data = util.getValues(payload, source, sep='.').reset_index(drop=True)
                inst = self.load_cf_records(source, data, payload)
                print(inst.columns)
                if source_meta_info.get('incrementLoader'):
                    inst = self.load_inc_data(inst, mapped_cols, payload)

            # inst['AGEING'] = inst['STATEMENT_DATE'].apply(lambda x: (datetime.datetime.now() - x)).dt.days
            print(inst.columns)
            if 'STATEMENT_DATE' in inst.columns:
                inst['AGEING'] = inst['STATEMENT_DATE'].apply(lambda x: (timenow - datetime.datetime.fromtimestamp(int(x/1000))).days)
            else:
                inst['AGEING'] = (timenow - datetime.datetime.fromtimestamp(int(payload['statementDate'].timestamp()/1000))).days 
            for col in inst.columns.tolist():
                inst[col].fillna(util.infer_dtypes(inst[col]), inplace=True)
            inst.to_csv('/tmp/output.csv')
            util.setValues(payload, self.properties['resultkey'], set_value=inst)

    def load_inc_data(self, inst, key_cols, payload):
        util = Utilities.Utilities()
        if 'prevStmtDate' in payload.keys():
            # source = inst['SOURCE'].unique()[0]
            source = payload['sourceIdNameMap'][inst['SOURCE'].unique()[0]]
            print(inst.columns)
            print(source)
            print(key_cols)
            print(payload['source_wise_mapped_cols'])
            # print('#'*100)
            key_cols = payload['source_wise_mapped_cols']
            stmtDate = payload['statementDate'].strftime("%d%m%Y")
            # source_key_cols = key_cols[payload['sourceIdNameMap'][inst['SOURCE'].unique()[0]]]
            print(inst.columns)
            source_key_cols = key_cols[inst['SOURCE'].unique()[0]]
            # force date-time columns as string (numeric date will inferred as floats if there are blanks in read_csv)

            inst['CARRY_FORWARD'] = inst['CARRY_FORWARD'].fillna('')
            current_df = inst.copy()

            mftpath = hashframe.config.get('mftpath')
            prev_exec_path = mftpath + "/{reconName}/{stmtDate}/OUTPUT/".format(
                stmtDate=payload['prevStmtDate'], reconName=payload['reconName'])

            matched_df = pd.read_csv(prev_exec_path + inst['SOURCE'].unique()[0] + '.csv',
                                     converters={})

            source_key_val=[val for key,val in source_key_cols.items()]

            # check if reversal records exists
            reversal_path = prev_exec_path + 'Self Matched.csv'

            if os.path.isfile(reversal_path):
                reversal_records = pd.read_csv(reversal_path, converters={})
                matched_df = pd.concat([matched_df, reversal_records]).drop_duplicates(subset='UNIQUE_SYS_COL',
                                                                                       keep='first')

            force_match_path=prev_exec_path +source + '_ForceMatched.csv'

            if os.path.isfile(force_match_path):
                forcematch_records = pd.read_csv(force_match_path, converters={})
                matched_df = pd.concat([matched_df, forcematch_records]).drop_duplicates(subset='UNIQUE_SYS_COL',
                                                                                       keep='first')

            matched_df.drop(columns=['LINK_ID','System_Idx'], errors='ignore', inplace=True)
            # drop duplicates to avoid cartesian products
            current_df = current_df.drop_duplicates(subset='UNIQUE_SYS_COL', keep='first')

            for col in current_df.columns.tolist():
                current_df[col].fillna(util.infer_dtypes(current_df[col]), inplace=True)

            left_out_data = current_df.merge(matched_df[source_key_val+['UNIQUE_SYS_COL']], on='UNIQUE_SYS_COL', indicator=True,
                                             suffixes=('', '_y'), how='outer')

            for col in left_out_data.columns.values:
                if col.endswith("_y"):
                    del left_out_data[col]

            left_out_data['CARRY_FORWARD'].fillna('N', inplace=True)
            left_out_data = left_out_data[
                (left_out_data['_merge'] == 'left_only') | (left_out_data['CARRY_FORWARD'] == 'Y')]
            del left_out_data['_merge']

            merge_cols = source_key_val + ['CARRY_FORWARD']
            inst = inst.merge(left_out_data[merge_cols+['UNIQUE_SYS_COL','System_Idx']], on=['UNIQUE_SYS_COL','System_Idx'], indicator=True, how='inner',suffixes=('','_y'))

            inst = inst[inst['_merge'] == 'both']
            for col in inst.columns.values:
                if col.endswith("_y"):
                    del inst[col]
            del inst['_merge']
        else:
            pass

        return inst
        

class FilterDuplicates(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "FilterDuplicates"
        self.name = "FilterDuplicates"
        self.properties = dict(source=None, duplicateStore=None, allowOneInMatch=True, keyColumns=[], sourceTag='',
                               inplace=True, markerCol='', resultKey='')

    def run(self, payload, debug):
        try:
            data = payload[self.properties["source"]]

            if 'allowOneInMatch' in self.properties and self.properties['allowOneInMatch']:
                keep = 'first'
            else:
                keep = False

            if not self.properties['duplicateStore'] in payload.keys():
                payload[self.properties['duplicateStore']] = {}

            if data.empty:
                pass
            else:
                duplicate_idx = data.duplicated(subset=self.properties["keyColumns"], keep=keep)

                if self.properties.get('inplace', False):
                    if 'markerCol' not in self.properties.keys():
                        raise KeyError("For inplace, markerCol is mandatory input.")
                    data[self.properties['markerCol']] = ''
                    data.loc[duplicate_idx, self.properties['markerCol']] = 'DUPLICATED'
                    payload['dropColumns'].append(self.properties['markerCol'])
                else:
                    payload[self.properties["duplicateStore"]][self.properties['sourceTag']] = data[duplicate_idx]
                    data = data.drop_duplicates(subset=self.properties["keyColumns"], keep=keep)

            payload[self.properties.get('resultKey', self.properties["source"])] = data
        except Exception as e:
            payload['error'] = dict(elementName="FilterDuplicates", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class NWayMatch(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "NWayMatch"
        col = dict(keyColumns=[], sumColumns=[], matchColumns=[])
        self.properties = dict(sources=[dict(source=None, columns=col, sourceTag="", subsetfilter=[])],
                               matchResult=None)

    def run(self, payload, debug):
        logger.info("N-Way Match Initiated")
        result = {}
        remainder = []
        util = Utilities.Utilities()

        debugfilepath = self.debugpath + self.elementId + '_'
        processAllRecords = self.properties.get('processAllRecords', False)
        matchColumnName = 'Final Match'
        for i in range(0, len(self.properties["sources"])):
            source = self.properties["sources"][i].copy()
            data = util.getValues(payload, source['source'], sep='.').reset_index(drop=True)
            if debug:
                fname = debugfilepath + source['sourceTag'].replace(' ', '_') + '_beforeprocessing.csv'
                data.to_csv(fname, index=False)

            # Do not allow matched records & records with null values
            sub_filters = ["df = df[df['%s'] != 'MATCHED']" % col for col in data.columns if ' Match' in col]
            if processAllRecords:
                sub_filters = []

            match_cols = source['columns'].get('matchColumns', []) + source['columns'].get('sumColumns', [])
            # match_cols.append(source['columns'].get('sumColumns', []))
            data.columns = [col.strip() for col in data.columns]
            for col in match_cols:
                if data[col].dtype == object:
                    sub_filters.append("df = df[df['{col}'].notnull() & (df['{col}']!='')]".format(col=col))
                else:
                    sub_filters.append("df = df[df['{col}'].notnull()]".format(col=col))
            filtered_data = prerecon.FilterExecutor().run(data, sub_filters, payload, "Filter" + str(i))

            util.setValues(payload, source['source'], set_value=filtered_data)
            remaining_data = data[~data.index.isin(filtered_data.index)]
            remainder.append(remaining_data)

        for i in range(0, len(self.properties["sources"]) - 1):
            leftsource = self.properties["sources"][i]
            leftcolumns = leftsource["columns"]
            for j in range(i + 1, len(self.properties["sources"])):
                rightsource = self.properties["sources"][j]
                rightdata = util.getValues(payload, rightsource['source'], sep='.')
                rightcolumns = rightsource["columns"]

                leftdata = util.getValues(payload, leftsource['source'], sep='.')

                leftmergedata = leftdata
                rightmergedata = rightdata

                leftdata.reset_index(inplace=True, drop=True)
                rightdata.reset_index(inplace=True, drop=True)

                # Dropping duplicates
                if leftsource.get('dropDuplicates', False):
                    leftdata.drop_duplicates(subset=leftcolumns.get('matchColumns', []), inplace=True)
                if rightsource.get('dropDuplicates', False):
                    rightdata.drop_duplicates(subset=rightcolumns.get('matchColumns', []), inplace=True)

                leftunfilterdata = pd.DataFrame()
                rightunfilterdata = pd.DataFrame()
                if leftsource.get('ruleFilters', []):
                    leftfiltermatch = leftsource['ruleFilters']
                    leftmergedata = prerecon.FilterExecutor().run(leftmergedata, leftfiltermatch)
                    leftunfilterdata = leftdata[~leftdata.index.isin(leftmergedata.index)]

                if rightsource.get('ruleFilters', []):
                    rightfiltermatch = rightsource['ruleFilters']
                    rightmergedata = prerecon.FilterExecutor().run(rightmergedata, rightfiltermatch)
                    rightunfilterdata = rightdata[~rightdata.index.isin(rightmergedata.index)]

                if debug:
                    ij = '%s%s' % (i, j)
                    lfname = debugfilepath + leftsource['sourceTag'].replace(' ', '') + '%s_leftbefore.csv' % ij
                    rfname = debugfilepath + rightsource['sourceTag'].replace(' ', '') + '%s_rightbefore.csv' % ij
                    leftmergedata.to_csv(lfname, index=False)
                    rightmergedata.to_csv(rfname, index=False)

                left, right = Matcher.Matcher().match(leftmergedata, rightmergedata,
                                                      leftsumColumns=leftcolumns.get('sumColumns', []),
                                                      rightsumColumns=rightcolumns.get('sumColumns', []),
                                                      leftmatchColumns=leftcolumns.get('matchColumns', []),
                                                      rightmatchColumns=rightcolumns.get('matchColumns', []),
                                                      isToleranceMatch=self.properties.get('isToleranceMatch', False),
                                                      toleranceValue=self.properties.get('toleranceValue', None),
                                                      isBucketMatch=self.properties.get('isBucketMatch', True),
                                                      bucketside=self.properties.get('bucketside', 'left'),
                                                      duplicateMatch=self.properties.get('matchDuplicateRecords', False))
                if debug:
                    ij = '%s%s' % (i, j)
                    lfname = debugfilepath + leftsource['sourceTag'].replace(' ', '') + '%s_leftafter.csv' % ij
                    rfname = debugfilepath + rightsource['sourceTag'].replace(' ', '') + '%s_rightafter.csv' % ij
                    left.to_csv(lfname, index=False)
                    right.to_csv(rfname, index=False)

                print("After NWAYMATCH LEFT:%s RIGHT:%s" % (len(left), len(right)))

                # adding reconId to both the sources
                left['RECON_EXECUTION_ID'] = int(payload['reconExecutionId'])
                right['RECON_EXECUTION_ID'] = int(payload['reconExecutionId'])

                left.drop(columns=[leftsource['sourceTag'] + ' GROUP_ID', rightsource['sourceTag'] + ' GROUP_ID',
                                   rightsource["sourceTag"] + " LINK_ID", rightsource["sourceTag"] + " CarryForward",
                                   rightsource["sourceTag"] + " Match"],
                          inplace=True, axis=1, errors='ignore')
                right.drop(columns=[leftsource['sourceTag'] + ' GROUP_ID', rightsource['sourceTag'] + ' GROUP_ID',
                                    leftsource["sourceTag"] + " LINK_ID", leftsource["sourceTag"] + " CarryForward",
                                    leftsource["sourceTag"] + " Match"],
                           inplace=True, axis=1, errors='ignore')

                if matchColumnName:
                    if matchColumnName in left.columns:
                        del left[matchColumnName]
                    if matchColumnName in right.columns:
                        del right[matchColumnName]

                left = left.rename(columns={'Matched': rightsource["sourceTag"] + " Match"})
                right = right.rename(columns={'Matched': leftsource["sourceTag"] + " Match"})

                left = left.rename(columns={'Matched': rightsource["sourceTag"] + " Match",
                                            "right_carryforward": rightsource['sourceTag'] + ' CarryForward',
                                            "right_link_id": rightsource["sourceTag"] + " LINK_ID"})
                left = left.rename(columns={'leftgrpId': leftsource['sourceTag'] + ' GROUP_ID',
                                            'rightgrpId': rightsource['sourceTag'] + ' GROUP_ID'}, errors='ignore')

                if not left.empty:
                    left.loc[left[rightsource["sourceTag"] + " Match"] == 'UNMATCHED', 'RECONCILIATION_STATUS'] = 'EXCEPTION'
                    left.loc[left[rightsource["sourceTag"] + " Match"] == 'MATCHED', 'RECONCILIATION_STATUS'] = 'RECONCILED'
                    left.loc[left[rightsource["sourceTag"] + " Match"] == 'UNMATCHED', 'MATCHING_EXECUTION_STATUS'] = 'UNMATCHED'
                    left.loc[left[rightsource["sourceTag"] + " Match"] == 'MATCHED', 'MATCHING_EXECUTION_STATE'] = 'SYSTEMMATCHED'
                    left.loc[left[rightsource["sourceTag"] + " Match"] == 'UNMATCHED', 'MATCHING_EXECUTION_STATE'] = 'SYSTEMUNMATCHED'

                right = right.rename(columns={'Matched': leftsource["sourceTag"] + " Match",
                                              "left_carryforward": leftsource['sourceTag'] + ' CarryForward',
                                              "left_link_id": leftsource["sourceTag"] + " LINK_ID"})
                right = right.rename(columns={'leftgrpId': leftsource['sourceTag'] + ' GROUP_ID',
                                              'rightgrpId': rightsource['sourceTag'] + ' GROUP_ID'}, errors='ignore')
                if not right.empty:
                    right.loc[right[leftsource["sourceTag"] + " Match"] == 'UNMATCHED', 'RECONCILIATION_STATUS'] = 'EXCEPTION'
                    right.loc[right[leftsource["sourceTag"] + " Match"] == 'MATCHED', 'RECONCILIATION_STATUS'] = 'RECONCILED'
                    right.loc[right[leftsource["sourceTag"] + " Match"] == 'UNMATCHED', 'MATCHING_EXECUTION_STATUS'] = 'UNMATCHED'
                    right.loc[right[leftsource["sourceTag"] + " Match"] == 'MATCHED', 'MATCHING_EXECUTION_STATE'] = 'SYSTEMMATCHED'
                    right.loc[right[leftsource["sourceTag"] + " Match"] == 'UNMATCHED', 'MATCHING_EXECUTION_STATE'] = 'SYSTEMUNMATCHED'

                # adding the unfiltered data back
                if not leftunfilterdata.empty:
                    # leftunfilterdata[rightsource["sourceTag"] + " Match"] = 'UNMATCHED'
                    leftunfilterdata[rightsource["sourceTag"] + " Match"] = ''
                    leftunfilterdata[rightsource['sourceTag'] + ' CarryForward'] = np.nan
                    left = pd.concat([left, leftunfilterdata])
                if not rightunfilterdata.empty:
                    # rightunfilterdata[leftsource["sourceTag"] + " Match"] = 'UNMATCHED'
                    rightunfilterdata[leftsource["sourceTag"] + " Match"] = ''
                    rightunfilterdata[leftsource['sourceTag'] + ' CarryForward'] = np.nan
                    right = pd.concat([right, rightunfilterdata])

                # Changing the MATCH Column
                if matchColumnName:
                    left[matchColumnName] = left[rightsource['sourceTag'] + " Match"]
                    right[matchColumnName] = right[leftsource['sourceTag'] + " Match"]

                util.setValues(payload, ref=self.properties['sources'][i]['source'], set_value=left)
                util.setValues(payload, ref=self.properties['sources'][j]['source'], set_value=right)

        for i in range(0, len(self.properties["sources"])):
            result_df = util.getValues(payload, self.properties["sources"][i]["source"])
            result_df = pd.concat([result_df, remainder[i]], axis=0).reset_index(drop=True)

            # force all blank status columns to unmatched
            # match_cols = [col for col in result_df.columns if ' Match' in col]
            # if match_cols:
            #     result_df[match_cols] = result_df[match_cols].fillna('UNMATCHED')

            util.setValues(result, self.properties["sources"][i]["sourceTag"], result_df)

        # assign will over-write the existing data
        for srcTag, value in result.items():
            if debug:
                fname = debugfilepath + srcTag.replace(' ', '_') + '_afterprocessing.csv'
                value.to_csv(fname, index=False)
            util.setValues(payload, self.properties['resultkey'] + '.' + srcTag, set_value=value)


class SingleSideMatch(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "SingleSideMatch"
        self.properties = dict()

    def run(self, payload, debug):
        try:
            result = {}
            remainder = []
            source = self.properties["sources"][0]
            processAllRecords = self.properties.get('processAllRecords', False)

            columns = source["columns"]
            utils = Utilities.Utilities()
            data = utils.getValues(payload, source["source"], sep='.').reset_index(drop=True)

            # Do not allow matched records & records with null values
            sub_filters = ["df = df[df['%s'] != 'MATCHED']" % col for col in data.columns if ' Match' in col]
            if processAllRecords:
                sub_filters = []
            match_cols = source['columns'].get('matchColumns', []) + source['columns'].get('sumColumns', [])
            # match_cols.append(source['columns'].get('sumColumns', []))
            for col in match_cols:
                if col in data:
                    if data[col].dtype == object:
                        sub_filters.append("df = df[df['{col}'].notnull() & (df['{col}']!='')]".format(col=col))
                    else:
                        sub_filters.append("df = df[df['{col}'].notnull()]".format(col=col))
            filtered_data = prerecon.FilterExecutor().run(data, sub_filters, payload, "FilterSelf")

            utils.setValues(payload, source['source'], set_value=filtered_data)
            remaining_data = data[~data.index.isin(filtered_data.index)]
            remainder.append(remaining_data)

            data = utils.getValues(payload, source["source"])
            if columns.get('debitCreditColumn'):
                cr_dr_indicator = columns.get('debitCreditColumn')
            else:
                raise KeyError('Dr/Cr mandatory for single side match, not defined.')
            data[cr_dr_indicator] = data[cr_dr_indicator].astype(str)

            if type(cr_dr_indicator) == list:
                cr_dr_indicator = cr_dr_indicator[0]
            #data[cr_dr_indicator] = data[cr_dr_indicator].apply(lambda x: re.match(x[0], x, re.I).group().upper())
            credit = data[data[cr_dr_indicator] == source.get('crSign', 'Cr')]
            debit = data[data[cr_dr_indicator] == source.get('drSign', 'Dr')]
            matchcolumns = columns.get('matchColumns', [])
            if cr_dr_indicator in matchcolumns:
                matchcolumns.remove(cr_dr_indicator)
            left, right = Matcher.Matcher().match(credit, debit,
                                                  leftmatchColumns=matchcolumns + columns.get('sumColumns', []),
                                                  rightmatchColumns=matchcolumns + columns.get('sumColumns', []))
            selfmatched = pd.concat([left, right], ignore_index=True)

            # drop psuedo columns appended by matcher function
            selfmatched.drop(labels=['right_carryforward', 'left_carryforward'], axis='columns', errors='ignore',
                             inplace=True)

            # selfmatched.rename(columns={'Matched': "Self Matched"}, inplace=True)
            selfmatched['Self Matched'] = selfmatched['Matched']
            selfmatched.loc[selfmatched["Self Matched"] == 'UNMATCHED', "Self Matched"] = ''

            payload[self.properties["sources"][0]["source"]] = selfmatched
            result[self.properties["sources"][0]["sourceTag"]] = payload[self.properties["sources"][0]["source"]].append(
                remainder[0])
            data = payload[self.properties["sources"][0]["source"]].append(remainder[0])
            utils.setValues(payload, self.properties['resultkey'] + '.' + self.properties['sources'][0]['sourceTag'], set_value=data)
        except Exception as e:
            payload['error'] = dict(elementName="SingleSideMatch", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class ExpressionEvaluator(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ExpressionEvaluator"

        self.properties = dict(expressions=[], source="dataframe", resultkey="dataframe")

    def run(self, payload, debug):
        expressions = self.properties.get('expressions', [])
        try:
            utils = Utilities.Utilities()
            df = utils.getValues(payload, self.properties['source']).copy()
            df = prerecon.FilterExecutor().run(df, expressions, payload=payload)
            utils.setValues(payload, self.properties['resultkey'], set_value=df)
        except Exception as e:
            payload['error'] = dict(elementName="ExpressionEval", type="critical", exception=str(e),
                                    traceback=traceback.format_exc(), expression=expressions)


class ProcessData(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ProcessData"
        self.properties = dict()

    def run(self, payload, debug):
        util = Utilities.Utilities()
        reconId = payload['reconId']
        # prepare map of source id and source name
        reconsrcmap = {}
        reconidnamemap = {}
        reconsources = list(self.mclient['sourceReference'].find({"reconId": reconId}))
        for rs in reconsources:
            reconsrcmap[str(rs['_id'])] = rs
            reconidnamemap[rs['source']] = str(rs['_id'])

        # Determine the matched and unmatched records based on condition(s) update into the current payload
        for key, data in payload.get('results', {}).items():
            match_cond = []
            un_match_cond = []

            # replace all non-ascii characters with spaces
            data.replace(to_replace=r'[^\x00-\x7F]+', value='', regex=True, inplace=True)
            columnDtype = []
            if not self.mclient['columnDtypes'].find({"reconId": reconId, "source": key}).count() > 0:
                for index, dtype in enumerate(data.dtypes):
                    columnDtype.append({'column': data.columns[index], 'dtype': self.typeMapper(str(dtype))})
                self.mclient['columnDtypes'].insert_one(
                    {"reconId": payload['reconId'], "source": key, "dtypes": columnDtype})

            drop_cols = payload.get("dropColumns", [])
            if drop_cols:
                data.drop(labels=drop_cols, axis='columns', errors='ignore', inplace=True)

            data['RECON_EXECUTION_ID'] = payload['reconExecutionId']
            execution_time = payload['reconExecutionTime'] * 1000
            data['EXECUTION_DATE_TIME'] = execution_time
            data.rename({"SOURCE": "SOURCE_NAME"})
            data['MATCHING_STATUS'] = 'UNMATCHED'

            # checking if custom match criteria is defined for this source
            sourceRefData = reconsrcmap.get(reconidnamemap.get(key, ''), {})
            if sourceRefData and sourceRefData.get('matchCriteria', []):
                smc = sourceRefData['matchCriteria']
                for mc in smc:
                    if not mc:
                        continue
                    matchsrc = mc.get('source')
                    if not matchsrc:
                        continue
                    print(mc)
                    if matchsrc in reconsrcmap:
                            print('matchsrc:  ',matchsrc)
                            match_cond.append(f"(data['{reconsrcmap[matchsrc]['source']} Match'] == '{mc['match'].upper()}')")
                            if mc.get('condition', ''):
                                cond = mc['condition']
                                if cond == 'and':
                                    cond = '&'
                                elif cond == 'or':
                                    cond = '|'
                                match_cond.append(cond)
                print(match_cond)
                if match_cond:
                    print(f"SOURCE:{key} Match Condition:{' '.join(match_cond)}")
                    data.loc[eval(' '.join(match_cond)), 'MATCHING_STATUS'] = 'MATCHED'
            else:
                if 'Final Match' in data.columns:
                    col = 'Final Match'
                    match_cond.append("(data['%s'] == 'MATCHED')" % col)
                    un_match_cond.append("(data['%s'] == 'UNMATCHED')" % col)
                else:
                    for col in data.columns:
                        if col.endswith(' Match') and 'Self Matched' != col:
                            match_cond.append("(data['%s'] == 'MATCHED')" % col)
                            un_match_cond.append("((data['%s'] == 'UNMATCHED') | (data['%s'] == ''))" % (col, col))

                if match_cond:
                    if self.properties.get('matched', '') == 'any':
                        data.loc[eval(" | ".join(match_cond)), "MATCHING_STATUS"] = 'MATCHED'
                        data.loc[eval(" & ".join(un_match_cond)), "MATCHING_STATUS"] = 'UNMATCHED'
                    else:
                        data.loc[eval(" & ".join(match_cond)), "MATCHING_STATUS"] = 'MATCHED'
                        data.loc[eval(" | ".join(un_match_cond)), "MATCHING_STATUS"] = 'UNMATCHED'

            if 'Self Matched' in data.columns:
                data['Self Matched'] = data['Self Matched'].fillna('')
                data.loc[data['Self Matched'] == 'MATCHED', 'MATCHING_STATUS'] = 'Reversal'

            print('-' * 30)
            print("SOURCE:", key)
            print("Matched COUNT:%s" % len(data[data['MATCHING_STATUS'] == 'MATCHED']))
            print("Un Matched COUNT:%s" % len(data[data['MATCHING_STATUS'] == 'UNMATCHED']))
            print('-' * 30)
            # Assigning the data to payload for further elements to use
            util.setValues(payload, self.properties['resultkey'] + '.' + key, set_value=data)

    def typeMapper(self, dtype):
        if dtype == 'object':
            return 'str'
        elif dtype == 'float64':
            return 'np.float64'
        elif dtype == 'int64':
            return 'np.int64'
        else:
            return 'np.datetime64'


class ElasticDumpData(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ElasticDumpData"
        self.properties = dict()

    def run(self, payload, debug):
        if payload.get('wizard', False):
            # Not inserting any data into elastic when running from wizard
            return

        ageing = []
        reconId = payload['reconId']
        recordtime = datetime.datetime.now().replace(microsecond=0)
        for key, esdata in payload.get('results', {}).items():
            # Inserting the matched unmatched records into elastic search
            sourcestructure = self.mclient['sourceReference'].find_one({"reconId": reconId, "source": key})
            rename = {}
            if sourcestructure:
                feeddetails = sourcestructure.get('feedDetails')
                for fd in feeddetails:
                    if fd['required']:
                        rename[fd['fileColumn']] = fd['UIDisplayName']
            esdata.rename(columns=rename, inplace=True)

            # Not inserting (un)matched data to ES
            '''esdict = {'reconName': payload['reconName'], '_index': reconId, 'created': recordtime,
                      'updated': recordtime, 'species': 'reconciledata', 'STATEMENT_DATE': recordtime}
            esdata = esdata.assign(**esdict)
            esdata.fillna('', inplace=True)
            es = hashframe.ElasticCollection(indexName=reconId, allow_unknown=True,
                                             schema={'test': {'type': 'string'}})
            finaldict = esdata.to_dict(orient='records')
            status, resp = helpers.bulk(es.es, finaldict, chunk_size=1000, request_timeout=200, max_retries=3,
                                        max_backoff=10)'''

            matched_df = esdata[esdata['MATCHING_STATUS'] == 'MATCHED']
            un_matched_df = esdata[esdata['MATCHING_STATUS'] == 'UNMATCHED']
            matchedamount = {}
            unmatchedamount = {}
            matchedcols = matched_df.columns
            unmatchedcols = un_matched_df.columns
            if 'AGEING' in unmatchedcols:
                agedict = un_matched_df['AGEING'].value_counts().to_dict()
                for k, v in agedict.items():
                    ageing.append({'ageing': k, 'count': v, 'source': key, 'reconId': reconId, '_id': str(uuid.uuid4()),
                                   '_index': dbName, 'updated': recordtime, 'created': recordtime,
                                   'species': 'reconageing'})
            if 'DEBIT_CREDIT_INDICATOR' in unmatchedcols and 'DC_AMOUNT' in unmatchedcols:
                un_matched_df['DC_AMOUNT'] = un_matched_df['DC_AMOUNT'].astype(np.float64)
                unmatchedamount = un_matched_df.groupby(by=['DEBIT_CREDIT_INDICATOR'])['DC_AMOUNT'].sum().to_dict()
            if 'DEBIT_CREDIT_INDICATOR' in matchedcols and 'DC_AMOUNT' in matchedcols:
                matched_df['DC_AMOUNT'] = matched_df['DC_AMOUNT'].astype(np.float64)
                matchedamount = matched_df.groupby(by=['DEBIT_CREDIT_INDICATOR'])['DC_AMOUNT'].sum().to_dict()

            amountdata = {'matchedcredit': matchedamount.get('C', 0), 'matcheddebit': matchedamount.get('D', 0),
                          'unmatchedcredit': unmatchedamount.get('C', 0), 'unmatcheddebit': unmatchedamount.get('D', 0),
                          'source': key, 'reconId': reconId, '_id': str(uuid.uuid4()),
                          '_index': dbName, 'updated': recordtime, 'created': recordtime, 'species': 'exceptionamounts'}
            ageing.append(amountdata)

        # inserting entries into elastic for graphs
        if ageing:
            es = hashframe.ElasticCollection(indexName=dbName, allow_unknown=True,
                                             schema={'test': {'type': 'string'}})
            status, resp = helpers.bulk(es.es, ageing, chunk_size=1000, request_timeout=200, max_retries=3,
                                        max_backoff=10)
            if not status:
                print("Unable to insert data into elasticsearch Reason:%s" % resp)
        else:
            print("Data not available to insert into ELASTICSEARCH")


class DumpData(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "DumpData"
        self.properties = dict()

    def run(self, payload, debug):
        try:

            reconId = payload['reconId']
            stmtDate = payload['statementDate'].strftime("%d%m%Y")
            outputPath = os.path.join(payload['source_path'], 'OUTPUT', reconId, stmtDate) + '/'
            if payload.get('wizard', False):
                outputPath = os.path.join(payload['source_path'], 'OUTPUT', reconId, 'wizard') + '/'
            logger.info('Storing data in path %s' % outputPath)
            if not os.path.exists(os.path.dirname(outputPath)):
                try:
                    os.makedirs(os.path.dirname(outputPath))
                except OSError as exc:  # Guard against race condition
                    if exc.errno != errno.EEXIST:
                        raise

            mode, header = 'w', True
            if payload.get('incremental', False) and os.listdir(outputPath):
                mode, header = 'a', False

            float_format = '%.{roundTo}f'.format(roundTo=int(self.properties.get('roundTo', 4)))
            # segregate matched and un-matched reports
            consolidated = False
            writer = pd.ExcelWriter(outputPath + 'ConsolidatedReport.xlsx', engine='xlsxwriter')

            for key, data in payload.get('results', {}).items():
                data.replace({'SOURCE': payload['sourceIdNameMap']}, inplace=True)
                if 'Self Matched' in data.columns:
                    consolidated = True
                    data['Self Matched'] = data['Self Matched'].fillna('')
                    reversal_data = data[data['Self Matched'] == 'MATCHED']
                    data = data[data['Self Matched'] != 'MATCHED']

                    if not reversal_data.empty:
                        reversal_data.to_csv(outputPath + "%s_Self_Matched.csv" % key, index=False, mode=mode,
                                             header=header, date_format='%d-%m-%Y %H:%M:%S', float_format=float_format,
                                             encoding='utf-8')
                        self.writeToExcel(writer, reversal_data, self.properties.get('exportType'), key + 'Reversals')
                        # data.to_csv(outputPath + "%s_Self_UnMatched.csv" % key, index=False, mode=mode,
                        #                      header=header, date_format='%d-%m-%Y %H:%M:%S', float_format=float_format,
                        #                      encoding='utf-8')
                        # self.writeToExcel(writer, data, self.properties.get('exportType'), key)
                        # continue
                data.to_csv('testdate.csv')
                try:
                    if 'EXECUTION_DATE_TIME' in data.columns:
                        data['EXECUTION_DATE_TIME'] = pd.to_datetime(data['EXECUTION_DATE_TIME'],
                                                                     unit='ms').dt.strftime('%d-%m-%Y %H:%M')
                    if 'STATEMENT_DATE' in data.columns:
                        data['STATEMENT_DATE'] = pd.to_datetime(data['STATEMENT_DATE'],
                                                                unit='ms').dt.strftime('%d-%m-%Y')
                    if 'CREATED_DATE' in data.columns:
                        data['CREATED_DATE'] = pd.to_datetime(data['CREATED_DATE'], unit='ms').dt.strftime('%d-%m-%Y')
                except Exception as e:
                    print("Exception in Converting epoch to human readable format:%s" % e)
                data.to_csv('aftertestdate.csv')
                matched_df = data[data['MATCHING_STATUS'] == 'MATCHED']
                un_matched_df = data[data['MATCHING_STATUS'] == 'UNMATCHED']

                if 'Exception Remarks' in matched_df.columns.tolist():
                    del matched_df['Exception Remarks']
                    consolidated = True

                self.writeToExcel(writer, data, self.properties.get('exportType'), key)
                matched_df.to_csv(outputPath + "%s.csv" % key, index=False, mode=mode, header=header,
                                  date_format='%d-%m-%Y %H:%M:%S', float_format=float_format, encoding='utf-8')
                un_matched_df.to_csv(outputPath + "%s_UnMatched.csv" % key, index=False,
                                     date_format='%d-%m-%Y %H:%M:%S', float_format=float_format, encoding='utf-8')


            if 'duplicateStore' in payload.keys():
                consolidated = True
                for key, data in payload['duplicateStore'].items():
                    data['Remarks'] = 'Duplicated'
                    data.to_csv(outputPath + '%s_Duplicated.csv' % key, index=False, mode=mode, header=header,
                                date_format='%d-%m-%Y %H:%M:%S', float_format=float_format, encoding='utf-8')
                    self.writeToExcel(writer, data, self.properties.get('exportType'), key + 'Duplicates')

            if 'custom_reports' in payload.keys():
                consolidated = True
                for key, data in payload['custom_reports'].items():
                    data.to_csv(outputPath + '%s.csv' % key, mode=mode, header=header, index=False,
                                date_format='%d-%m-%Y %H:%M:%S', float_format=float_format, encoding='utf-8')
                    self.writeToExcel(writer, data, self.properties.get('exportType'), key)

            if 'reconSummary' in payload.keys():
                consolidated = True
                payload['reconSummary'].to_csv(outputPath + 'recon_summary.csv', mode=mode, header=header, index=False,
                                               date_format='%d-%m-%Y %H:%M:%S', float_format=float_format,
                                               encoding='utf-8')

                self.writeToExcel(writer, payload['reconSummary'], self.properties.get('exportType'),
                                  payload['reconName'] + ' Summary')
            
            if 'glreconSummary' in payload.keys():
                payload['glreconSummary'].to_csv(outputPath + 'gl_recon_summary.csv', mode=mode, header=header, index=False,
                                               date_format='%d-%m-%Y %H:%M:%S', float_format=float_format,
                                               encoding='utf-8')

                self.writeToExcel(writer, payload['glreconSummary'], self.properties.get('exportType'),
                                  payload['reconName'] + ' Gl Summary')  

            ###   AUTH WAITING CARRY FWD  ######
            if 'prevStmtDate' in payload.keys():
                prevdatepath = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT',payload['reconId'], payload['prevStmtDate'])
                print(prevdatepath)
                for authfile in  glob.glob(prevdatepath+'/'+'*auth*.csv'):
                    shutil.move(authfile,os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', payload['reconId'], payload['statementDate'].strftime("%d%m%Y"))) 

           # if not payload.get('wizard', False):
            #    self.moveToProcessed(payload=payload)
            
            recon_meta_info = self.mclient['reconMetaInfo'].find_one({"reconName": payload['reconName']})
            if payload.get('incremental', False):
                self.moveToProcessed(payload=payload)

            if consolidated:
               writer.save()
            
            ## Move Output file Or Input file to Processed path ##
            self.mclient = pymongo.MongoClient(mongohost)[dbName]
            movetoprocess = self.mclient['feeddata']
            move_feeddata = movetoprocess.find_one({'reconId':payload['reconId']})
            
            if (move_feeddata) and ('moveToProcess' in move_feeddata.keys()):
                # for feeddata in move_feeddata['moveToProcess']:
                feeddatas = move_feeddata['moveToProcess']
                if not isinstance(feeddatas, list):
                    feeddatas = [feeddatas]
                for feeddata in feeddatas:
                    filePattern = []
                    if feeddata['processSourceType'] == 'SFTP':
                        if (feeddata['pemkey'] == '') or (feeddata['pemkey'] == None):
                            feeddata['pemkey'] = None
                        else:
                            feeddata['pemkey'] = os.path.join(hashframe.config.get('mftpath'),'sftppemkey',feeddata['pemkey'])
                        if feeddata['processPassword'] == '':
                            feeddata['processPassword'] = None
                        if feeddata['processPort'] == '':
                            feeddata['processPort'] = None
                        else:
                            feeddata['processPort'] = int(feeddata['processPort'])
                        for pattern in feeddata['processfilepat']:
                            filePattern.append(payload['statementDate'].strftime(pattern))
                        outputpath = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', payload['reconId'],payload['statementDate'].strftime('%d%m%Y'))
                        if feeddata['dateFolderPattern'] != '':
                            datefolder = payload['statementDate'].strftime(feeddata['dateFolderPattern'])
                            feeddata['remotePath'] = os.path.join(feeddata['remotePath'], datefolder)
                        feeddata['processRemoteProcessPath'] = feeddata['processRemoteProcessPath']
                        print(outputpath)
                        if os.path.exists(outputpath):
                            with pysftp.Connection(host=feeddata['processhost'], username=feeddata['processUsername'], port=feeddata['processPort'], password=feeddata['processPassword'],private_key=feeddata['pemkey'], cnopts=cnopts) as sftp:
                                if sftp.exists(feeddata['processRemoteProcessPath']):
                                    for fpattern in filePattern:
                                        for outfile in  glob.glob(outputpath+'/'+ fpattern + '*'):
                                            sftp.put(outfile, feeddata['processRemoteProcessPath'] + '/' + os.path.split(outfile)[1])
                                            if sftp.exists(feeddata['processRemoteProcessPath'] + '/' + os.path.split(outfile)[1]):
                                                print('Output file moved to outputpath')
                                else:
                                    print('remote processed path is not present')
                        else:
                            print('No output folder to move output files')
            if (move_feeddata) and ('sftp' in move_feeddata.keys()):
                status, sourcesList = self.getSources(payload['reconId'])
                sftp_feeddata = move_feeddata['sftp']
                
                for doc in move_feeddata['sftp']:
                    stmtdate = payload['statementDate'] + relativedelta(days=int(doc['tdate']),months=int(doc['tmonth']))
                    filepattern = stmtdate.strftime(doc['filePattern'])
                    for source in sourcesList:
                        if (source == doc['sourceName']) and (doc['moveInputToProcess']):
                            print(doc)
                            if (doc['pemkey'] == '') or (doc['pemkey'] == None):
                                doc['pemkey'] = None
                            else:
                                doc['pemkey'] = os.path.join(hashframe.config.get('mftpath'),'sftppemkey',doc['pemkey'])
                            if doc['password'] == '':
                                doc['password'] = None
                            if doc['port'] == '':
                                doc['port'] = None
                            else:
                                doc['port'] = int(doc['port'])
                            with pysftp.Connection(host=doc['host'], username=doc['userName'], port=doc['port'], password=doc['password'],private_key=doc['pemkey'], cnopts=cnopts) as sftp:
                                if (sftp.exists(doc['remotePath'])) and (sftp.exists(doc['remoteProcessPath'])):
                                    for files in sftp.listdir_attr(doc['remotePath']):
                                        if files.filename.startswith(filepattern):
                                            print('checking',files.filename)
                                            sftp.rename(doc['remotePath'] + '/' + files.filename, doc['remoteProcessPath'] + '/' + files.filename)
                                        if sftp.exists(doc['remoteProcessPath'] + '/' + files.filename):
                                            print(files.filename)
                                            print('Input file moved to Processed Path')
                                else:
                                    print('No remotepath or remoteprocessed path')


            logger.info('=====> Recon Execution Completed <=====')
            print('=====> Recon Execution Completed <=====')
        except Exception as e:
            payload['error'] = dict(elementName="DumpData", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())
    
    def fillNaNValues(self,data):
        for col in data.columns.tolist():
            if  str(data[col].dtype) == 'float64':
                data[col] = data[col].fillna(0).astype(np.float64)
            elif str(data[col].dtype) == 'object':
                data[col] = data[col].fillna('').astype(str)
            else:
                print("col is of dif type %s"%col)
        
        return data

    def changeColumnNames(self,data,payload):
        sources = data['SOURCE'].unique().tolist()
        for source in sources:
            source_df = data.loc[data['SOURCE'] == source]
            sourceReference = list(self.mclient['sourceReference'].find({"reconName": payload['reconName'],
                                                                         "source": source}))

    # Move files to processed folder to avoid duplicate data loading
    def generateJSONFile(self,sourceData):
        jsonList = []
        if sourceData.get('requiredColumns',[]):
            mappingList = sourceData.get('MappingList',[])
            for eachCol in sourceData.get('requiredColumns',[]):
                if eachCol in mappingList:
                    jsonList.append({'MDL_FIELD_ID': eachCol, 'UI_DISPLAY_NAME': mappingList[eachCol], 'WIDTH': 'null',
                                     'MANDATORY': 'M', 'MDL_FIELD_DATA_TYPE': 'TEXT'})
        else:
            print("col is not present")
        print(jsonList)

    def buildRequiredColumns(self, struct):
        requiredColumns = []
        for eachKey in struct:
            if eachKey == 'feedDetails':
                for eachColumnDict in struct[eachKey]:
                    if eachColumnDict.get('required',True) == True:
                        requiredColumns.append(eachColumnDict['fileColumn'])
        logger.info("No of columns required for the source %s is %s"%(struct['source'],len(requiredColumns)))
        return requiredColumns

    def moveToProcessed(self, payload={}):
        processed_path = payload['source_path'] + 'PROCESSED'
        if not os.path.exists(processed_path):
            os.makedirs(processed_path)

        for file in payload.get('filesLoaded'):
            exists = processed_path + os.sep + file.split('/')[-1]
            if os.path.exists(exists):
                os.remove(exists)

            if os.path.isfile(file):
                shutil.move(file, processed_path)
    
    def moveOutputToProcessed(self, payload={}):
        processed_path = payload['source_path'] + 'PROCESSED' + '/' + payload['reconId']
        if not os.path.exists(processed_path):
            os.makedirs(processed_path)

        outputPath = os.path.join(payload['source_path'],'OUTPUT',payload['reconId'])
        stmtDate = payload['statementDate'].strftime("%d%m%Y")
        for direct in os.listdir(outputPath):
            if direct == stmtDate:
                exists = processed_path + direct
                if os.path.exists(exists):
                    shutil.rmtree(exists)
                if os.path.isdir(outputPath + '/' + direct):
                    shutil.move(direct, processed_path)

    def getSources(self,recon_id):
        self.mclient = pymongo.MongoClient(mongohost)[dbName]
        coll = self.mclient['sourceReference']
        sourceDetails = list(coll.find({'reconId':recon_id}))
        sources = []
        for eachSource in sourceDetails:
            sources.append(eachSource.get('source',''))
        if len(sources)>0:
            return True,sources
        else:
            return False,'no sourcere details found in mongo'

    def writeToExcel(self, excelWriter=None, dataframe=None, exportType='', key=''):
        if exportType != 'singleSheet':
            dataframe.to_excel(excelWriter, sheet_name=key, index=False, engine='xlsxwriter')
            # worksheet = excelWriter.sheets[key]    # pull worksheet object
            # for idx, col in enumerate(dataframe):  # loop through all columns
            #     series = dataframe[col]
            #     max_len = max((
            #         series.astype(str).map(len).max(),  # len of largest item
            #         len(str(series.name))  # len of column name/header
            #     )) + 1  # adding a little extra space
            #     worksheet.set_column(idx, idx, max_len)  # set column width
            # worksheet = excelWriter.sheets[key]
            # if dataframe.empty:
            #     for i, col in enumerate(dataframe.columns):
            #         column_len = 5
            #         column_len = max(column_len, len(col)) + 2
            #         worksheet.set_column(i, i, column_len)
            # else:
            #     for i, col in enumerate(dataframe.columns):
            #         column_len = dataframe[col].astype(str).str.len().max()
            #         column_len = max(column_len, len(col)) + 2
            #         worksheet.set_column(i, i, column_len)
        else:
            row = 0
            spaces = 1
            header_row = pd.DataFrame([{"header": key}])
            print('*'*100)
            print('headers:', header_row)
            header_row.to_excel(excelWriter, sheet_name=key, startrow=row, startcol=0, index=False,
                                header=None)
            row += 1
            dataframe.to_excel(excelWriter, sheet_name=key, startrow=row, startcol=0, index=False)
            row = row + len(dataframe.index) + spaces + 1


class VLookup(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "VLookup"
        self.properties = dict(data="", lookup="", dataFields=[], lookupFields=[], includeCols=[], restoreCols=[],
                               markers={'colName': 'value'}, resultkey='')

    def run(self, payload, debug):
        try:
            util = Utilities.Utilities()
            data = util.getValues(payload, self.properties['data']).copy().reset_index(drop=True)
            lookup = util.getValues(payload, self.properties['lookup']).copy().reset_index(drop=True)

            data_field = self.properties['dataFields']
            lookup_field = self.properties.get('lookupFields', [])
            include_cols = self.properties.get('includeCols', [])
            marker_cols = self.properties.get('markers', {})

            # incase if look_up data is empty, initialize original data.
            if lookup.empty:
                for key in marker_cols.keys():
                    data[key] = data.get(key, '')

                for col in include_cols:
                    if col not in data.columns:
                        data[col] = ''

                util.setValues(payload, self.properties['resultkey'], data)
                return

            if lookup_field:
                lookup.drop_duplicates(subset=lookup_field, keep='first', inplace=True)

                if self.properties.get('dataFieldsFilter', []):
                    data = prerecon.FilterExecutor().run(data, self.properties.get('dataFieldsFilter', []),
                                                               payload=payload)
                if self.properties.get('lookupFieldsFilter', []):
                    lookup = prerecon.FilterExecutor().run(lookup, self.properties.get('lookupFieldsFilter', []),
                                                                 payload=payload)

                # use retain column when doing multiple vlookups on single frame to retain previous values
                restore_frame = data[[col for col in self.properties.get('restoreCols', []) if col in data.columns]]
                # DataFrame.update() works only on nan values
                for col in restore_frame:
                    restore_frame[col].replace(util.infer_dtypes(restore_frame[col]), np.nan, inplace=True)

                # Remove existing marker columns if exists in lookup data & re-init with new values
                for column, value in marker_cols.items():
                    if column in lookup.columns:
                        del lookup[column]
                    lookup[column] = value
                    include_cols.append(column)

                # Remove if look up columns already exists in loaded data, avoid duplicate columns on re-look up
                result_field = data.columns.tolist()
                for col in include_cols:
                    if col in data.columns:
                        del data[col]

                    if col not in result_field:
                        result_field.append(col)

                lookup = lookup[lookup_field + include_cols]
                lookup_data = data.merge(lookup, left_on=data_field, right_on=lookup_field, how='left',
                                         suffixes=('', '_y'))
                for col in lookup_data.columns:
                    if '_y' in col:
                        del lookup_data[col]

                # Modify DataFrame in place using non-NA values from passed DataFrame.
                if not restore_frame.empty:
                    lookup_data.update(restore_frame, overwrite=False)

                for col in result_field:
                    lookup_data[col].fillna(util.infer_dtypes(lookup_data[col]), inplace=True)

                util.setValues(payload, self.properties['resultkey'], lookup_data)

        except Exception as e:
            payload['error'] = dict(elementName="VLookup", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class ReportGenerator(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ReportGenerator"
        self.properties = dict(source=None, filterConditions=[], columnNameList=[], reportName="", resultKey="",
                               drop="")

    def run(self, payload, debug):
        try:
            utils = Utilities.Utilities()
            report_df = pd.DataFrame()
            for source in self.properties['sources']:
                org_df = utils.getValues(payload, source['source'])
                org_df.reset_index(inplace=True, drop=True)
                df = org_df.copy()

                # if empty frame ignore computations
                if df.empty:
                    continue

                # Applying the Filter Conditions
                if source.get('filterConditions', []):
                    df = prerecon.FilterExecutor().run(df, source['filterConditions'], payload=payload)

                # if drop is set, removes the filtered records from original source frame
                if source.get('drop', False):
                    remaining_df = org_df[~org_df.index.isin(df.index)]
                    utils.setValues(payload, source['source'], remaining_df)

                # if frame is empty then concat with join_axes converts integer values to float
                if report_df.empty:
                    report_df = df
                else:
                    # incase if filters results in empty dataframe, to avoid loss of column index during concat use keycolumn
                    join_axes = pd.Index(
                        self.properties['keycolumns']) if 'keycolumns' in self.properties.keys() else df.columns
                    report_df = pd.concat([report_df, df], join_axes=[join_axes])

                # duplicate need to eliminate below block of code (already handled by drop)
                if self.properties.get('discardRecord', False):
                    report_df = report_df.reset_index(drop=True)
                    undiscarded = prerecon.FilterExecutor().run(report_df, source['discardConditions'],
                                                                      payload=payload)
                    utils.setValues(payload, source['source'], set_value=undiscarded)
                    report_df = report_df[~report_df.index.isin(undiscarded.index)]

                if self.properties.get('writeToDB', False):
                    collection = self.properties.get('collection', 'report_details')
                    # clean up dataframe before posting to DB
                    report_df.fillna('', inplace=True)
                    report_df.columns = [c.replace('.', '') for c in report_df.columns]

                    self.mclient[collection].insert(
                        {'reportName': self.properties.get('reportName', ""), 'statementDate': payload['statementDate'],
                         'source': source['sourceTag'], 'reconName': payload['reconName'],
                         'reconProcess': payload['reconProcess'],
                         "created": utils.getUtcTime(), 'partnerId': '54619c820b1c8b1ff0166dfc',
                         'details': report_df.to_dict(orient='records')})

            # Apply post filters after loading all the sources
            df = report_df.copy()
            if 'postFilters' in self.properties.keys():
                df = prerecon.FilterExecutor().run(df, self.properties.get('postFilters', []), payload=payload)

            if self.properties.get('writeToFile', False):
                if 'custom_reports' not in payload.keys():
                    payload['custom_reports'] = {self.properties.get('reportName', "Report"): df}
                else:
                    payload['custom_reports'][self.properties.get('reportName', 'Report')] = df

        except Exception as e:
            payload['error'] = dict(elementName="ReportGenerator", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class GenerateReconSummary(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "GenerateReconSummary"
        self.properties = dict(
            sources=[dict(sourceTag="", aggrCol=[], matched='all/any')], groupbyCol=[])

    def run(self, payload, debug):
        unmatched_df=pd.DataFrame()
        try:
            summary_dict = dict(reconName=payload['reconName'], statementDate=payload['statementDate'],
                                reconType=payload['reconProcess'], reportName="ReconSummary", details=[],
                                reconId=payload['reconId'])
            
            gl_summary_dict = dict(reconName=payload['reconName'], statementDate=payload['statementDate'],
                                reconType=payload['reconProcess'], reportName="ReconSummary", details=[],
                                reconId=payload['reconId'])

            summary_list = []
            summary_source = []
            gl_summary_list = []
            gl_summary_source = []
            glcollist = []
            glcurrlist = []
            glnamelist = []
            glcrdrlist = []
            openbaldata = {}
            closebaldata = {}
            reorder_cols = ["Source"]
            totalInput = 0
            gltotalInput = 0
            matchType = self.properties.get('matched', '')
            # todo ui should send groupby columns as an array.
            summary_cols = collections.OrderedDict(
                [("STATEMENT_DATE",0),("Matched Amount", 0.0), ("Matched Count", 0), ("UnMatched Count", 0),
                 ("UnMatched Amount", 0.0), ("Reversal Amount", 0.0), ("Reversal Count", 0),
                 ("Carry-Forward Matched Amount", 0.0), ("Carry-Forward Matched Count", 0),
                 ("Carry-Forward UnMatched Amount", 0.0), ("Carry-Forward UnMatched Count", 0),
                 ("Force Matched Count", 0), ("Force Matched Amount", 0.0)])
            
            gl_summary_cols = collections.OrderedDict(
                [("GL_NUMBER", ''),('CURRENCY',''),("GL_NAME",''),
                 ("STATEMENT_DATE",0),("Matched Amount", 0.0), ("Matched Count", 0), ("UnMatched Count", 0),
                 ("UnMatched Amount", 0.0), ("Debit-Matched Amount", 0.0), ("Credit-Matched Amount",0.0),
                 ("Debit-Matched Count", 0), ("Credit-Matched Count",0),("Debit-UnMatched Amount", 0.0), ("Credit-UnMatched Amount",0.0),
                 ("Debit-UnMatched Count", 0), ("Credit-UnMatched Count",0),
                 ("Reversal Amount", 0.0), ("Reversal Count", 0),
                 ("Carry-Forward Matched Amount", 0.0), ("Carry-Forward Matched Count", 0),
                 ("Carry-Forward UnMatched Amount", 0.0), ("Carry-Forward UnMatched Count", 0),
                 ("Force Matched Count", 0), ("Force Matched Amount", 0.0)])

            for source, data in payload.get('results', {}).items():
                # check if data exists (incremental loads may generate empty dataframes)
                if data.empty:
                    totalInput += len(data)
                else:
                    unmatched_df = unmatched_df.append(data[data['MATCHING_STATUS'] == 'UNMATCHED'])
                    reporting_cols = payload['summaryColumns'].get(source, {})
                    reorder_cols.extend(reporting_cols.get('GroupBy', []))
                    totalInput += len(data)
                    data.replace({'SOURCE': payload['sourceIdNameMap']}, inplace=True)
                    datalist,summary = self.compute_stats(data.copy(), aggrCol=reporting_cols.get('aggrCols', []),
                                           groupbyCol=["Source"] + reporting_cols.get('GroupBy', ['STATEMENT_DATE']),
                                           matchType=matchType)
                    # This is to add the source actual name into the recon_summary.csv
                    datalist[0]['sourceId'] = datalist[0]['Source#']
                    datalist[0]['Source'] = source
                    # del datalist[0]['Source#']
                    summary_list.extend(datalist)
                    summary_source.extend(summary)

            if len(summary_list) == 0:
                if payload.get('wizard', False):
                    summary_dict['details'] = []
                    summary_dict['totalInput'] = 0
                    summary_dict['totalMatched'] = 0
                    summary_dict['totalUnmatched'] = 0
                    summary_dict['totalMatchedAmount'] = 0.0
                    summary_dict['totalUnmatchedAmount'] = 0.0
                    self.mclient['wizard_recon_summary'].insert(summary_dict)
                return

            summary_df = pd.DataFrame(summary_list)
            columnslist=summary_df.columns.to_list().remove('Source#')
            summary_df=summary_df.groupby(['Source#']).sum().reset_index()
            print (summary_df)
            source_df = pd.DataFrame(summary_source)

            # Swap column names from 'Amount#Matched'(pivoted result) to 'Matched Amount'
            rename_mapper = {}
            for col in summary_df.columns:
                if 'Amount#' in col or 'Count#' in col:
                    aggr, match_status = tuple(col.split('#'))
                    rename_mapper[col] = match_status + ' ' + aggr
                else:
                    rename_mapper[col] = col.rstrip('#')

            # missing and Reorder of Columns
            summary_df = self.missingSummary(summary_df, summary_cols)
            summary_source = self.missingSummary(source_df, summary_cols)

            # add missing summary cols to dataframe to avoid column alignment issues
            for column, value in summary_cols.items():
                if column in summary_df.columns:
                    summary_df[column] = summary_df[column].fillna(value=value)
                else:
                    summary_df[column] = value

            # merge closing balances on sources if exists
            if 'closingBalances' in payload.keys():
                closing_balances = pd.DataFrame(payload['closingBalances'])
                summary_df = summary_df.merge(closing_balances, on='Source', how='left')
            else:
                summary_df['Closing Balance'] = 0.0

            # Re-order source columns to first index
            summary_df = summary_df.loc[:, ~summary_df.columns.duplicated()]
            summary_df.replace({'Source': payload['sourceIdNameMap']}, inplace=True)
            source = summary_df[reorder_cols]
            summary_df.drop(labels=reorder_cols, axis=1, inplace=True)
            summary_df = summary_df[list(summary_cols.keys()) + ['Closing Balance']]

            for idx, value in enumerate(reorder_cols):
                summary_df.insert(idx, value, source.loc[:, value])

            if 'STATEMENT_DATE' in self.properties.get('groupbyCol', []):
                pass
            else:
                summary_df.insert(len(reorder_cols), 'Statement Date', payload['statementDate'])

            summary_df.insert(len(reorder_cols) + 1, 'Execution Date Time', datetime.datetime.now())
            summary_df.sort_values(by='Execution Date Time', inplace=True, ascending=False)

            summary_df.fillna('', inplace=True)
            summary_source.fillna('',inplace=True)

            doc = self.mclient['recon_execution_details_log'].find_one(
                {"reconName": payload['reconName'], "jobStatus": "Running"},
                sort=[('reconExecutionId', -1)])
           
            if 'STATEMENT_DATE' in summary_df.columns.tolist():
                summary_df['STATEMENT_DATE']=pd.to_datetime(summary_df['STATEMENT_DATE'],unit='ms').dt.strftime('%Y-%m-%d')
            
            Before_Filter=[]
            for i in payload['summarybeforefilter']:
                k,v=list(i.items())[0]
                query = {"_id": bson.ObjectId(k)}
                datalen=self.mclient['sourceReference'].find_one(query)
                if datalen:
                    summary_df['Source'].to_list()
                    if datalen['source'] in summary_df['Source'].to_list():
                        Before_Filter.append(v)
            summary_df['Before Filter']=Before_Filter
            summary_df['Matched Count']=summary_df['Matched Count'].astype('int64')
            summary_df['UnMatched Count']=summary_df['UnMatched Count'].astype('int64')
            summary_df['After Filter']=summary_df['Matched Count']+summary_df['UnMatched Count']
            summary_df['UnMatched Amount']=summary_df['UnMatched Amount'].apply(lambda x: '%.3f' % x)
            summary_df['UnMatched Amount']=summary_df['UnMatched Amount'].astype('float64')

            payload['reconSummary'] = summary_df
            # Over writing Same dict details and writing Source wise summary
            summary_dict['details'] = summary_source.to_dict(orient='records')
            summary_dict['reconExecutionId'] = doc.get('reconExecutionId', 1) if doc else 1
            summary_dict['totalInput'] = totalInput
            summary_dict['totalMatched'] = int(summary_df['Matched Count'].sum() + summary_df['Reversal Count'].sum() + \
                                           summary_df['Carry-Forward Matched Count'].sum())
            summary_dict['totalUnmatched'] = int(summary_df['UnMatched Count'].sum() + summary_df[
                'Carry-Forward UnMatched Count'].sum())
            summary_dict['totalMatchedAmount'] = summary_df['Matched Amount'].sum() + summary_df[
                'Reversal Amount'].sum() + summary_df['Carry-Forward Matched Amount'].sum()
            summary_dict['totalUnmatchedAmount'] = summary_df['UnMatched Amount'].sum() + summary_df[
                'Carry-Forward UnMatched Amount'].sum()
            if 'Dr/Cr' in unmatched_df.columns:
                glsummary = []
                glsummary_dict = {}
                if 'glname' in [x.lower() for x in unmatched_df.columns]:
                    glnum = unmatched_df.GLName.unique().tolist()
                    # for glno in unmatched_df.GLName.unique():
                    # grouplist=['x'].append('source')
                    # df= df.groupby(grouplist)
                    for glno in glnum:
                        gldf=unmatched_df[unmatched_df['GLName']==glno]
                        spec_chars = ["!",'"',"#","%","&","'","(",")",
                                        "*","+",",","-",".","/",":",";","<",
                                        "=",">","?","@","[","\\","]","^","_",
                                        "`","{","|","}","~","–"]
                        for char in spec_chars:
                            gldf['GLName'] = gldf['GLName'].str.replace(char,'')
                        if len(gldf)>0:
                            glname=gldf.GLName.unique()[0]
                            glsummary_dict['GLNAME']=glname
                            glsummary_dict['Drcount'] = len(gldf[gldf['Dr/Cr']=='DR'])
                            glsummary_dict['DrAmount'] = gldf[gldf['Dr/Cr']=='DR']['Amount'].sum()
                            glsummary_dict['Crcount'] = len(gldf[gldf['Dr/Cr']=='CR'])
                            glsummary_dict['CrAmount'] = gldf[gldf['Dr/Cr']=='CR']['Amount'].sum()
                            glsummary_dict['MaxAgeing'] = str(gldf['AGEING'].max())
                            glsummary.append(glsummary_dict.copy())
                            # print(glsummary)
                summary_dict['Glsummary'] = glsummary
                summary_dict['Drcount'] = len(unmatched_df[unmatched_df['Dr/Cr']=='DR'])
                summary_dict['DrAmount'] = unmatched_df[unmatched_df['Dr/Cr']=='DR']['Amount'].sum()
                summary_dict['Crcount'] = len(unmatched_df[unmatched_df['Dr/Cr']=='CR'])
                summary_dict['CrAmount'] = unmatched_df[unmatched_df['Dr/Cr']=='CR']['Amount'].sum()
                summary_dict['MaxAgeing']=str(unmatched_df['AGEING'].max())
            self.mclient['recon_summary'].insert(summary_dict)

            ###########  Gl ##############
            stmtD = payload['statementDate'].strftime("%d%m%Y")
            mClient1 = self.mclient['gl_balance']
            master_df = pd.DataFrame()
            master_path = os.path.join(hashframe.config.get('mftpath'), 'masterdata', '60408cc7325076001d96cfe4', 'Nostro_Mapping_new.csv')
            if os.path.exists(master_path):
                master_df = pd.read_csv(master_path,dtype=str)
            for source, data in payload.get('results', {}).items():
                if len(payload['glColumns'][source]['aggrCols']) > 0:
                    if payload['glColumns'][source]['aggrCols'][0] in data.columns:
                        data[payload['glColumns'][source]['aggrCols'][0]] = data[payload['glColumns'][source]['aggrCols'][0]].astype(str)
                        if data.empty:
                            gltotalInput += len(data)
                        else:
                            if len(payload['OPENING_BALANCE'][source]) > 0:
                                gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName': source})
                                final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                                # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                                for glnum in final_gl:
                                # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                                    data[payload['glColumns'][source]['aggrCols'][0]] = data[payload['glColumns'][source]['aggrCols'][0]].astype(str)
                                    opendata = data[data[payload['glColumns'][source]['aggrCols'][0]] == glnum]
                                    if 'CARRY_FORWARD' in data.columns:
                                        opendata = opendata[opendata['CARRY_FORWARD'] != 'Y']
                                    opening_bal = [x for x in opendata[payload['OPENING_BALANCE'][source][0]].unique() if str(x) != '0' and str(x) != '0.0' and str(x) != None and str(x) != 'nan' and str(x) != 'NaN' and str(x) != '']
                                    if len(opening_bal) > 0:
                                        opening_bal = opening_bal[0]
                                        # opening_bal = str(opening_bal).replace('-','')
                                        opening_bal = str(opening_bal).replace(',','')
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": opening_bal,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)

                                    elif 'prevStmtDate' in payload:
                                        PREV_DATE=payload['prevStmtDate']
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL":0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                        else:
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)

                            elif len(payload['glColumns'][source]['aggrCols']) > 0:
                                gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName':source})
                                final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                                # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                                for glnum in final_gl:
                                    opendata = data[data[payload['glColumns'][source]['aggrCols'][0]] == glnum]
                                    if 'CARRY_FORWARD' in data.columns:
                                        opendata = opendata[opendata['CARRY_FORWARD'] != 'Y']
                                    if 'prevStmtDate' in payload:
                                        PREV_DATE=payload['prevStmtDate']
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL":0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                        else:
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                            
                            elif 'OPENING_BALANCE' in data.columns:
                                gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName': source})
                                final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                                # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                                for glnum in final_gl:
                                # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                                    data[payload['glColumns'][source]['aggrCols'][0]] = data[payload['glColumns'][source]['aggrCols'][0]].astype(str)
                                    opendata = data[data[payload['glColumns'][source]['aggrCols'][0]] == glnum]
                                    if 'CARRY_FORWARD' in data.columns:
                                        opendata = opendata[opendata['CARRY_FORWARD'] != 'Y']
                                    opening_bal = [x for x in opendata['OPENING_BALANCE'].unique() if str(x) != '0' and str(x) != '0.0' and str(x) != None and str(x) != 'nan' and str(x) != 'NaN' and str(x) != '']
                                    if len(opening_bal) > 0:
                                        opening_bal = opening_bal[0]
                                        # opening_bal = str(opening_bal).replace('-','')
                                        opening_bal = str(opening_bal).replace(',','')
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": opening_bal,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    # else:
                                    elif 'prevStmtDate' in payload:
                                        PREV_DATE=payload['prevStmtDate']
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'Account Number':glnum, 'sourceName':source}
                                        mydoc = mClient1.find_one(myquery)
                                        if mydoc:
                                            if 'CLOSING BAL' in mydoc.keys():
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": float(mydoc['CLOSING BAL']),"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                            else:
                                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL":0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                        else:
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum, 'sourceName':source},{"$set": {"OPENING BAL": 0,"CLOSING BAL":0,'ExecutionId':payload['reconExecutionId']}}, upsert = True)


                            reporting_cols = payload['summaryColumns'].get(source, {})
                            glcol = payload['glColumns'].get(source, {})
                            glcrdr = payload['glCrDrColumns'].get(source, {})
                            glcurrcol = payload['glCurrColumns'].get(source,{})
                            glnamecol = payload['glNameColumns'].get(source,{})
                            glcrdrlist.extend(glcrdr.get('aggrCols',[]))
                            glcurrlist.extend(glcurrcol.get('aggrCols',[]))
                            glnamelist.extend(glnamecol.get('aggrCols',[]))
                            glcollist.extend(glcol.get('aggrCols', []))

                            ## uncomment for merging glname and currency ##

                            # if (len(glcurrcol.get('aggrCols',[])) > 0) and (len(glnamecol.get('aggrCols',[])) > 0):
                            #     # data[glnamecol.get('aggrCols',[])[0]] = data[glnamecol.get('aggrCols',[])[0]] + '  (' + data[glcurrcol.get('aggrCols',[])[0]] + ')'
                            #     data.loc[data[glnamecol.get('aggrCols',[])[0]] != '',glnamecol.get('aggrCols',[])[0]] = data[glnamecol.get('aggrCols',[])[0]] + '  (' + data[glcurrcol.get('aggrCols',[])[0]] + ')'
                            
                            if (len(glcrdrlist) == 0) and 'Dr/Cr' in data.columns:
                                glcrdr = {'aggrCols': ['Dr/Cr']}
                                glcrdrlist.extend(glcrdr.get('aggrCols',[]))
                            if (len(glcrdrlist) == 0) and 'Dr/Cr Ind' in data.columns:
                                glcrdr = {'aggrCols': ['Dr/Cr Ind']}
                                glcrdrlist.extend(glcrdr.get('aggrCols',[]))
                            reorder_cols.extend(reporting_cols.get('GroupBy', []))
                            gltotalInput += len(data)
                            data.replace({'SOURCE': payload['sourceIdNameMap']}, inplace=True)
                            datalist,summary = self.gl_compute_stats(data.copy(), aggrCol=reporting_cols.get('aggrCols', []),
                                                groupbyCol=['Source'] + glcol.get('aggrCols', []) + glnamecol.get('aggrCols',[]) + glcurrcol.get('aggrCols',[]) + reporting_cols.get('GroupBy', ['STATEMENT_DATE']),
                                                matchType=matchType)
                            
                            gl_summary_list.extend(datalist)
                            gl_summary_source.extend(summary)
                            
            if len(gl_summary_list) == 0:
                return

            gl_summary_df = pd.DataFrame(gl_summary_list)
            gl_source_df = pd.DataFrame(gl_summary_source)
            gl_summary_df.to_csv('/opt/ngerecon/mft/gldff.csv',index=False)
            # Swap column names from 'Amount#Matched'(pivoted result) to 'Matched Amount'
            rename_mapper = {}
            for col in gl_summary_df.columns:
                if 'Amount#' in col or 'Count#' in col:
                    print(col.split('#'))
                    aggr, match_status = tuple(col.split('#'))
                    print(aggr,match_status)
                    rename_mapper[col] = match_status + ' ' + aggr
                else:
                    rename_mapper[col] = col.rstrip('#')

            # missing and Reorder of Columns
            gl_summary_df = self.glmissingSummary(gl_summary_df, gl_summary_cols)
            gl_summary_source = self.glmissingSummary(gl_source_df, gl_summary_cols)
            # add missing summary cols to dataframe to avoid column alignment issues
            for column, value in gl_summary_cols.items():
                if column in gl_summary_df.columns:
                    gl_summary_df[column] = gl_summary_df[column].fillna(value=value)
                else:
                    gl_summary_df[column] = value
            # merge closing balances on sources if exists
            if 'closingBalances' in payload.keys():
                closing_balances = pd.DataFrame(payload['closingBalances'])
                gl_summary_df = gl_summary_df.merge(closing_balances, on='Source', how='left')
            else:
                gl_summary_df['Closing Balance'] = 0.0

            # Re-order source columns to first index
            gl_summary_df = gl_summary_df.loc[:, ~gl_summary_df.columns.duplicated()]
            gl_summary_df.replace({'Source': payload['sourceIdNameMap']}, inplace=True)
            source = gl_summary_df[reorder_cols]
            gl_summary_df.drop(labels=reorder_cols, axis=1, inplace=True)
            if glcollist:
                for x in glcollist:
                    if x in gl_summary_df.columns:
                        gl_summary_df['GL_NUMBER'] = gl_summary_df[x].fillna(gl_summary_df['GL_NUMBER'])
            
            # comment this
            #### 27 currency 5 line
            if glcurrlist:
                print(glcurrlist)
                for x in glcurrlist:
                    if x in gl_summary_df.columns:
                        gl_summary_df['CURRENCY'] = gl_summary_df[x].fillna(gl_summary_df['CURRENCY'])
            if glnamelist:
                for x in glnamelist:
                    if x in gl_summary_df.columns:
                        gl_summary_df['GL_NAME'] = gl_summary_df[x].fillna(gl_summary_df['GL_NAME'])
            gl_summary_df = gl_summary_df[list(gl_summary_cols.keys()) + ['Closing Balance']]

            for idx, value in enumerate(reorder_cols):
                gl_summary_df.insert(idx, value, source.loc[:, value])

            #if 'STATEMENT_DATE' in self.properties.get('groupbyCol', []):
            #    pass
            #else:
             #   summary_df.insert(len(reorder_cols), 'Statement Date', payload['statementDate'])

            gl_summary_df.insert(len(reorder_cols) + 1, 'Execution Date Time', datetime.datetime.now())

            #### 27 currency 3 line comment 
            if 'CURRENCY' in gl_summary_df.columns:
                gl_summary_df.sort_values(by=['CURRENCY','Execution Date Time'], inplace=True, ascending=False)
            else:
                gl_summary_df.sort_values(by='Execution Date Time', inplace=True, ascending=False)

            gl_summary_df.fillna('', inplace=True)
            gl_summary_source.fillna('',inplace=True)
            doc = self.mclient['recon_execution_details_log'].find_one(
                {"reconName": payload['reconName'], "jobStatus": "Running"},
                sort=[('reconExecutionId', -1)])
            if 'STATEMENT_DATE' in gl_summary_df.columns.tolist():
                gl_summary_df['STATEMENT_DATE']=pd.to_datetime(gl_summary_df['STATEMENT_DATE'],unit='ms').dt.strftime('%d-%m-%Y')
            glName = gl_summary_df['GL_NAME'].unique().tolist()
            gl_summary_df = gl_summary_df.fillna('')
            gl_summary_df['GL_NUMBER'] = gl_summary_df['GL_NUMBER'].astype(str)
            if (len(glName) == 1) and ('' in glName):
                gl_summary_df=gl_summary_df.groupby(['Source','GL_NUMBER']).sum().reset_index()
            else:
                gl_summary_df=gl_summary_df.groupby(['GL_NUMBER','GL_NAME','CURRENCY','Source']).sum().reset_index()
            list1 = gl_summary_df['Debit-Matched Amount'].unique().tolist() + gl_summary_df['Credit-Matched Amount'].unique().tolist() + gl_summary_df['Debit-UnMatched Amount'].unique().tolist() + gl_summary_df['Credit-UnMatched Amount'].unique().tolist()
            list1 = list(set(list1))
            list1 = [x for x in list1 if str(x) != '0' and str(x) != '0.0' and str(x) != None and str(x) != 'nan' and str(x) != 'NaN' and str(x) != '' and str(x) != 0 and str(x) != 0.0]
            if len(list1) > 0:
                if (len(gl_summary_df['Debit-Matched Amount'].unique() > 1)) or (len(gl_summary_df['Credit-Matched Amount'].unique() > 1)) or (len(gl_summary_df['Debit-UnMatched Amount'].unique() > 1)) or (len(gl_summary_df['Credit-UnMatched Amount'].unique() > 1)):
                    gl_summary_df['Matched Amount'] = gl_summary_df['Debit-Matched Amount'] + gl_summary_df['Credit-Matched Amount']
                    gl_summary_df['UnMatched Amount'] = gl_summary_df['Debit-UnMatched Amount'] + gl_summary_df['Credit-UnMatched Amount']
                    gl_summary_df['Matched Count'] = gl_summary_df['Debit-Matched Count'] + gl_summary_df['Credit-Matched Count']
                    gl_summary_df['UnMatched Count'] = gl_summary_df['Debit-UnMatched Count'] + gl_summary_df['Credit-UnMatched Count']
            
            # payload['glreconSummary'] = gl_summary_df
            
            # gl_summary_df=gl_summary_df.groupby(['Source','GL_NUMBER','GL_NAME']).sum().reset_index()
            gl_summary_df['STATEMENT_DATE'] = payload['statementDate'].strftime("%d-%m-%Y")
            gl_summary_df['Execution Date Time'] = datetime.datetime.now()
            # exit()
            for source, data in payload.get('results', {}).items():
                if (len(payload['CLOSING_BALANCE'][source]) > 0):
                    gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName': source})
                    final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                    # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                    for glnum in final_gl:
                        if not master_df.empty:
                            curr = master_df[master_df['Account_Number'] == glnum]['Account Currency'].unique().tolist()
                            if len(curr) > 0:
                                curr = curr[0]
                            else:
                                curr = ''
                        else:
                            curr = ''
                    # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                        closedata = data[(data[payload['glColumns'][source]['aggrCols'][0]] == glnum)]
                        if (not gl_summary_df.empty) and ('GL_NAME' in gl_summary_df.columns):
                            glname = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]['GL_NAME'].unique().tolist()
                        else:
                            glname = []
                        glname = [x for x in glname  if str(x) != 'nan' or str(x) != '']
                        if len(glname) > 0:
                            glname = glname[0]
                        elif not master_df.empty:
                            glname = master_df[master_df['Account_Number'] == glnum]['Account Name'].unique().tolist()
                            if len(glname) > 0:
                                glname = glname[0]
                            else:
                                glname = ''
                        else:
                            glname = ''
                        if 'CARRY_FORWARD' in data.columns:
                            closedata = closedata[closedata['CARRY_FORWARD'] != 'Y']
                        closing_bal = [x for x in closedata[payload['CLOSING_BALANCE'][source][0]].unique() if str(x) != '0' and str(x) != '0.0' and str(x) != None and str(x) != 'nan' and str(x) != 'NaN' and str(x) != '']
                        if len(closing_bal) > 0:
                            closing_bal = closing_bal[0]
                            # closing_bal = str(closing_bal).replace('-','')
                            closing_bal = str(closing_bal).replace(',','')
                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                        
                        elif 'prevStmtDate' in payload:
                            PREV_DATE=payload['prevStmtDate']
                            myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum, 'sourceName':source}
                            mydoc = mClient1.find_one(myquery)
                            if mydoc:
                                if not gl_summary_df.empty:
                                    calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]
                                    if not calclosedata.empty:
                                        closing_bal = float(mydoc['CLOSING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                        closing_bal = round(closing_bal, 2)
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['CLOSING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                else:
                                    mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['CLOSING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                        else:
                            myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'Account Number':glnum,'sourceName':source,'stmtDate':stmtD}
                            mydoc = mClient1.find_one(myquery)
                            if mydoc:
                                if not gl_summary_df.empty:
                                    calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum) & (gl_summary_df['Source'] == source)]
                                    if not calclosedata.empty:
                                        closing_bal = float(mydoc['OPENING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                        closing_bal = round(closing_bal, 2)
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                else:
                                    mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                            else:
                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":0,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                
                elif len(payload['glColumns'][source]['aggrCols']) > 0:
                    # if len(payload['glColumns'][source]['aggrCols']) > 0:
                    gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName': source})
                    final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                    # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                    for glnum in final_gl:
                        if not master_df.empty:
                            curr = master_df[master_df['Account_Number'] == glnum]['Account Currency'].unique().tolist()
                            if len(curr) > 0:
                                curr = curr[0]
                            else:
                                curr = ''
                        else:
                            curr = ''
                        opendata = data[data[payload['glColumns'][source]['aggrCols'][0]] == glnum]
                        if 'CARRY_FORWARD' in data.columns:
                            opendata = opendata[opendata['CARRY_FORWARD'] != 'Y']
                        if (not gl_summary_df.empty) and ('GL_NAME' in gl_summary_df.columns) :
                            glname = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]['GL_NAME'].unique().tolist()
                        else:
                            glname = []
                        glname = [x for x in glname if str(x) != 'nan' or str(x) != '']
                        if len(glname) > 0:
                            glname = glname[0]
                        elif not master_df.empty:
                            glname = master_df[master_df['Account_Number'] == glnum]['Account Name'].unique().tolist()
                            if len(glname) > 0:
                                glname = glname[0]
                            else:
                                glname = ''
                        else:
                            glname = ''
                        if 'prevStmtDate' in payload:
                            PREV_DATE=payload['prevStmtDate']
                            myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum,'sourceName':source}
                            mydoc = mClient1.find_one(myquery)
                            if mydoc:
                                if not gl_summary_df.empty:
                                    calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]
                                    if not calclosedata.empty:
                                        closing_bal = float(mydoc['CLOSING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                        closing_bal = round(closing_bal, 2)
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                else:
                                    mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                        else:
                            myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source}
                            mydoc = mClient1.find_one(myquery)
                            if mydoc:
                                if not gl_summary_df.empty:
                                    calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]
                                    
                                    if not calclosedata.empty:
                                        closing_bal = float(mydoc['OPENING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                        closing_bal = round(closing_bal, 2)
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                else:
                                    mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                            else:
                                mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"OPENING BAL":0,"OPENING BAL":0,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)

                elif 'CLOSING_BALANCE' in data.columns:
                    gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId'],'sourceName': source})
                    final_gl = data[payload['glColumns'][source]['aggrCols'][0]].unique().tolist() + gl_numbers
                    # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                    for glnum in final_gl:
                        if not master_df.empty:
                            curr = master_df[master_df['Account_Number'] == glnum]['Account Currency'].unique().tolist()
                            if len(curr) > 0:
                                curr = curr[0]
                            else:
                                curr = ''
                        else:
                            curr = ''
                    # for glnum in data[payload['glColumns'][source]['aggrCols'][0]].unique():
                        closedata = data[(data[payload['glColumns'][source]['aggrCols'][0]] == glnum)]
                        if (not gl_summary_df.empty) and ('GL_NAME' in gl_summary_df.columns):
                            glname = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]['GL_NAME'].unique().tolist()
                        else:
                            glname = []
                        glname = [x for x in glname  if str(x) != 'nan' or str(x) != '']
                        if len(glname) > 0:
                            glname = glname[0]
                        elif not master_df.empty:
                            glname = master_df[master_df['Account_Number'] == glnum]['Account Name'].unique().tolist()
                            if len(glname) > 0:
                                glname = glname[0]
                            else:
                                glname = ''
                        else:
                            glname = ''
                        if 'CARRY_FORWARD' in data.columns:
                            closedata = closedata[closedata['CARRY_FORWARD'] != 'Y']
                        closing_bal = [x for x in closedata['CLOSING_BALANCE'].unique() if str(x) != '0' and str(x) != '0.0' and str(x) != None and str(x) != 'nan' and str(x) != 'NaN' and str(x) != '']
                        if len(closing_bal) > 0:
                            closing_bal = closing_bal[0]
                            # closing_bal = str(closing_bal).replace('-','')
                            closing_bal = str(closing_bal).replace(',','')
                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                        else:
                            if 'prevStmtDate' in payload:
                                PREV_DATE=payload['prevStmtDate']
                                myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':PREV_DATE,'Account Number':glnum, 'sourceName':source}
                                mydoc = mClient1.find_one(myquery)
                                if mydoc:
                                    if not gl_summary_df.empty:
                                        calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source)]
                                        if not calclosedata.empty:
                                            closing_bal = float(mydoc['CLOSING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                            closing_bal = round(closing_bal, 2)
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                        else:
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['CLOSING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['CLOSING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                            else:
                                myquery = {'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'Account Number':glnum,'sourceName':source,'stmtDate':stmtD}
                                mydoc = mClient1.find_one(myquery)
                                if mydoc:
                                    if not gl_summary_df.empty:
                                        calclosedata = gl_summary_df[(gl_summary_df['GL_NUMBER'] == glnum) & (gl_summary_df['Source'] == source)]
                                        if not calclosedata.empty:
                                            closing_bal = float(mydoc['OPENING BAL']) + (float(calclosedata['Credit-Matched Amount'].sum()) + float(calclosedata['Credit-UnMatched Amount'].sum())) - (float(calclosedata['Debit-Matched Amount'].sum()) + float(calclosedata['Debit-UnMatched Amount'].sum()))
                                            closing_bal = round(closing_bal, 2)
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":closing_bal,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                        else:
                                            mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                    else:
                                        mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":mydoc['OPENING BAL'],"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)
                                else:
                                    mClient1.find_one_and_update({'reconName':payload['reconName'],'reconId':payload['reconId'],'reconProcess':payload['reconProcess'],'stmtDate':stmtD,'Account Number':glnum,'sourceName':source},{"$set": {"CLOSING BAL":0,"Account Name":glname, "Currency":curr,'ExecutionId':payload['reconExecutionId']}}, upsert = True)


            # for glsource, gldata in payload.get('results', {}).items():
            #     if 'OPENING_BALNCE' in gldata.columns:

            gl_numbers = mClient1.distinct('Account Number',{'reconId':payload['reconId']})
            sourcedict = payload['sourceIdNameMap'].values()
            stmtdate = payload['statementDate'].strftime('%d%m%Y')
            sourcedict = [x for x in sourcedict if str(x) != '']
            gl_summary_df['Opening Balance'] = 0
            for source,glnum in itertools.product(sourcedict,gl_numbers):
                myquery = {'reconId':payload['reconId'],'sourceName':source,'Account Number':glnum,'stmtDate':stmtdate}
                doc = mClient1.find_one(myquery)
                if doc:
                    print(doc)
                    if not 'OPENING BAL' in doc.keys():
                        gl_summary_df.loc[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source),'Opening Balance'] = 0
                    else:    
                        gl_summary_df.loc[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source),'Opening Balance'] = doc['OPENING BAL']
                    if not 'CLOSING BAL' in doc.keys():
                        gl_summary_df.loc[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source),'Closing Balance'] = 0
                    else:
                        gl_summary_df.loc[(gl_summary_df['GL_NUMBER'] == glnum)&(gl_summary_df['Source'] == source),'Closing Balance'] = doc['CLOSING BAL']
            # gl_summary_df=gl_summary_df.groupby(['Source','GL_NUMBER']).sum().reset_index()
            doc = self.mclient['recon_execution_details_log'].find_one(
                {"reconName": payload['reconName'], "jobStatus": "Running"},
                sort=[('reconExecutionId', -1)])
            payload['glreconSummary'] = gl_summary_df
            gl_summary_dict['details'] = gl_summary_df.to_dict(orient='records')
            self.mclient['gl_custom_reports'].insert(gl_summary_dict)

            # Over writing Same dict details and writing Source wise summary
            # gl_summary_dict['details'] = gl_summary_source.to_dict(orient='records')
            gl_summary_dict['details'] = gl_summary_df.to_dict(orient='records')
            gl_summary_dict['reconExecutionId'] = doc.get('reconExecutionId', 1) if doc else 1
            gl_summary_dict['totalInput'] = gltotalInput
            gl_summary_dict['totalMatched'] = int(gl_summary_df['Matched Count'].sum() + gl_summary_df['Reversal Count'].sum() + \
                                           gl_summary_df['Carry-Forward Matched Count'].sum())
            gl_summary_dict['totalUnmatched'] = int(gl_summary_df['UnMatched Count'].sum() + gl_summary_df[
                'Carry-Forward UnMatched Count'].sum())
            gl_summary_dict['totalMatchedAmount'] = gl_summary_df['Matched Amount'].sum() + gl_summary_df[
                'Reversal Amount'].sum() + gl_summary_df['Carry-Forward Matched Amount'].sum()
            gl_summary_dict['totalUnmatchedAmount'] = gl_summary_df['UnMatched Amount'].sum() + gl_summary_df[
                'Carry-Forward UnMatched Amount'].sum()
            self.mclient['gl_recon_summary'].insert(gl_summary_dict)
            gl_summary_df.to_csv('/opt/ngerecon/mft/gldf.csv',index=False)    
            

            # Insert Statement Date Summary
            summary_dict['details'] = summary_df.to_dict(orient='records')
            self.mclient['custom_reports'].insert(summary_dict)

            # Over writing Same dict details and writing Source wise summary
            summary_dict['details'] = summary_source.to_dict(orient='records')
            summary_dict['reconExecutionId'] = doc.get('reconExecutionId', 1) if doc else 1
            summary_dict['totalInput'] = totalInput
            summary_dict['totalMatched'] = int(summary_df['Matched Count'].sum() + summary_df['Reversal Count'].sum() + \
                                           summary_df['Carry-Forward Matched Count'].sum())
            summary_dict['totalUnmatched'] = int(summary_df['UnMatched Count'].sum() + summary_df[
                'Carry-Forward UnMatched Count'].sum())
            summary_dict['totalMatchedAmount'] = summary_df['Matched Amount'].sum() + summary_df[
                'Reversal Amount'].sum() + summary_df['Carry-Forward Matched Amount'].sum()
            summary_dict['totalUnmatchedAmount'] = summary_df['UnMatched Amount'].sum() + summary_df[
                'Carry-Forward UnMatched Amount'].sum()
            self.mclient['recon_summary'].insert(summary_dict)
            if payload.get('wizard', False):
                self.mclient['wizard_recon_summary'].insert(summary_dict)
        except Exception as e:
            print(traceback.format_exc())
            payload['error'] = dict(elementName="GenerateReconSummary", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())

    def compute_stats(self, data=None, aggrCol=[], groupbyCol=[], matchType='all'):
        data['matched_status'] = ''
        data['Count'] = 1
        print(data.columns)
        data['Amount'] = data[aggrCol].fillna(0.0).sum(axis=1)
        data.rename(columns={"SOURCE": "Source"}, inplace=True)

        data['matched_status'] = 'UnMatched'
        data.loc[data['MATCHING_STATUS'] == 'MATCHED', 'matched_status'] = 'Matched'

        if 'Self Matched' in data.columns:
            data['Self Matched'] = data['Self Matched'].fillna('')
            data.loc[data['Self Matched'] == 'MATCHED', 'matched_status'] = 'Reversal'

        if 'CARRY_FORWARD' in data.columns:
            data.loc[(data['CARRY_FORWARD'] == 'Y') & (
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Carry-Forward Matched'
            data.loc[(data['CARRY_FORWARD'] == 'Y') & (
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Carry-Forward UnMatched'

        # Recon Summary For Date Wise
        pivot_df = pd.pivot_table(data, index=groupbyCol, columns=['matched_status'], values=['Count', 'Amount'],
                                  aggfunc=np.sum).reset_index()
        
        # Recon Summary For source Wise
        pivot_source = pd.pivot_table(data, index=['Source'], columns=['matched_status'], values=['Count', 'Amount'],
                                  aggfunc=np.sum).reset_index()

        pivot_df.columns = pivot_df.columns.to_series().str.join('#')
        pivot_source.columns = pivot_source.columns.to_series().str.join('#')

        summary_list = pivot_df.to_dict(orient='records')
        source_summary = pivot_source.to_dict(orient='records')

        return summary_list, source_summary


    def gl_compute_stats(self, data=None, aggrCol=[], groupbyCol=[], matchType='all'):
        data['matched_status'] = ''
        data['Count'] = 1
        data['Amount'] = data[aggrCol].fillna(0.0).sum(axis=1)
        data.rename(columns={"SOURCE": "Source"}, inplace=True)
        for x in groupbyCol:
            if x != 'Source':
                glcol = x

        data['matched_status'] = 'UnMatched'
        data.loc[data['MATCHING_STATUS'] == 'MATCHED', 'matched_status'] = 'Matched'

        if 'Self Matched' in data.columns:
            data['Self Matched'] = data['Self Matched'].fillna('')
            data.loc[data['Self Matched'] == 'MATCHED', 'matched_status'] = 'Reversal'

        if 'CARRY_FORWARD' in data.columns:
            data.loc[(data['CARRY_FORWARD'] == 'Y') & (
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Carry-Forward Matched'
            data.loc[(data['CARRY_FORWARD'] == 'Y') & (
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Carry-Forward UnMatched'
            
        if 'Dr/Cr' in data.columns:
            data.loc[(data['Dr/Cr'].str.lower() == 'cr')&(
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Credit-Matched'
            data.loc[(data['Dr/Cr'].str.lower() == 'cr')&(
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Credit-UnMatched'
            data.loc[(data['Dr/Cr'].str.lower() == 'dr')&(
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Debit-Matched'
            data.loc[(data['Dr/Cr'].str.lower() == 'dr')&(
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Debit-UnMatched'
        
        if 'Dr/Cr Ind' in data.columns:
            data.loc[(data['Dr/Cr Ind'].str.lower() == 'cr')&(
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Credit-Matched'
            data.loc[(data['Dr/Cr Ind'].str.lower() == 'cr')&(
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Credit-UnMatched'
            data.loc[(data['Dr/Cr Ind'].str.lower() == 'dr')&(
                data['matched_status'] == 'Matched'), 'matched_status'] = 'Debit-Matched'
            data.loc[(data['Dr/Cr Ind'].str.lower() == 'dr')&(
                data['matched_status'] == 'UnMatched'), 'matched_status'] = 'Debit-UnMatched'

        # Recon Summary For Date Wise
        pivot_df = pd.pivot_table(data, index=groupbyCol, columns=['matched_status'], values=['Count', 'Amount'],
                                  aggfunc=np.sum).reset_index()

        # Recon Summary For source Wise
        # pivot_source = pd.pivot_table(data, index=glcol, columns=['matched_status'], values=['Count', 'Amount'],
        pivot_source = pd.pivot_table(data, index=['Source'], columns=['matched_status'], values=['Count', 'Amount'],
                                  aggfunc=np.sum).reset_index()

        pivot_df.columns = pivot_df.columns.to_series().str.join('#')
        pivot_source.columns = pivot_source.columns.to_series().str.join('#')

        summary_list = pivot_df.to_dict(orient='records')
        source_summary = pivot_source.to_dict(orient='records')

        return summary_list, source_summary



    def missingSummary(self, summary, summary_cols):
        # Swap column names from 'Amount#Matched'(pivoted result) to 'Matched Amount'
        rename_mapper = {}
        for col in summary.columns:
            if 'Amount#' in col or 'Count#' in col:
                aggr, match_status = tuple(col.split('#'))
                rename_mapper[col] = match_status + ' ' + aggr
            else:
                rename_mapper[col] = col.rstrip('#')

        summary.rename(columns=rename_mapper, inplace=True)

        # add missing summary cols to dataframe to avoid column alignment issues
        for column, value in summary_cols.items():
            if column in summary.columns:
                summary[column] = summary[column].fillna(value=value)
            else:
                summary[column] = value
        return summary
    
    def glmissingSummary(self, summary, gl_summary_cols):
        # Swap column names from 'Amount#Matched'(pivoted result) to 'Matched Amount'
        rename_mapper = {}
        for col in summary.columns:
            if 'Amount#' in col or 'Count#' in col:
                aggr, match_status = tuple(col.split('#'))
                rename_mapper[col] = match_status + ' ' + aggr
            else:
                rename_mapper[col] = col.rstrip('#')

        summary.rename(columns=rename_mapper, inplace=True)

        # add missing summary cols to dataframe to avoid column alignment issues
        for column, value in gl_summary_cols.items():
            if column in summary.columns:
                summary[column] = summary[column].fillna(value=value)
            else:
                summary[column] = value
        return summary


class ReconMetaInfo(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ReconMetaInfo"
            
    def run(self, payload, debug):
        collection = self.mclient['recon_meta_info']
        reconDict = {"reconName": payload['reconName'], "reconProcess": payload['reconProcess'],
                     "reconId": payload['reconId'], "reportDetails": [],
                     "reconExecutionId": payload['reconExecutionId'],
                     'stmtdate': int(payload['statementDate'].timestamp())}
        
        report = self.mclient['report_data']
        reportDetails = list(report.find({'reconId':payload['reconId']}))
        listOfFilename = []
        if reportDetails:
            for doc in reportDetails:
                status,reportfiles = Report.Report().reportbuilder(payload,doc)
                if status:
                    listOfFilename=listOfFilename+reportfiles

        for key, data in payload.get('results', {}).items():
            reconDict['reportDetails'].extend([{'displayname': key + ' Matched', 'filename': '%s.csv' % key, "source": key},
                                               {'displayname': key + ' Unmatched',
                                                'filename': "%s_UnMatched.csv" % key, "source": key}])

            if 'Self Matched' in payload['results'][key]:
                reconDict['reportDetails'].append(
                    {'displayname': key + ' Self Match', 'filename': '%s_Self_Matched.csv' % key, "source": key})

        if 'duplicateStore' in payload.keys():
            for key, data in payload['duplicateStore'].items():
                reconDict['reportDetails'].extend(
                    [{'displayname': key + ' Duplicated', 'filename': '%s_Duplicated.csv' % key, "source": key}])

        if 'custom_reports' in payload.keys():
            for key, data in payload['custom_reports'].items():
                reconDict['reportDetails'].extend(
                    [{'displayname': key + ' Report', 'filename': '%s_Report.csv' % key, "source": "Reports"}])

        if 'custom_reports_excel' in payload.keys():
            for key, data in payload['custom_reports_excel'].items():
                reconDict['reportDetails'].extend(
                    [{'displayname': key + ' Report', 'filename': '%s_Report.xlsx' % key, "source": "Reports"}])

        if 'reconSummary' in payload.keys():
            reconDict['reportDetails'].append(
                {'displayname': "Recon Summary", 'filename': 'recon_summary.csv', "source": 'Recon Summary'})
            reconDict['reportDetails'].append(
                {'displayname': 'Consolidated Report', 'filename': 'ConsolidatedReport.xlsx', 'source': 'Consolidated Report'}
            )
        if 'glreconSummary' in payload.keys():
            reconDict['reportDetails'].append(
                {'displayname': "Gl Recon Summary", 'filename': 'gl_recon_summary.csv', "source": 'Gl Recon Summary'})

        if 'reports' in payload.keys():
            for report in payload['reports']:
                reconDict['reportDetails'].append(payload['reports'][report])

        if listOfFilename:
            for filename in listOfFilename:
                files = filename.split('.')[0]
                reconDict['reportDetails'].extend(
                    [{'displayname': files + ' Reports', 'filename': '%s.xlsx' % files, "source": 'Both'}])

        collection.insert(reconDict)

class AddPostMatchRemarks(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "AddMatchingRemarks"
        self.name = "AddMatchingRemarks"
        self.properties = dict(source='', remarkCol='',
                               remarks={"matchRemarks": "", "selfRemarks": ""},
                               how='all/any', resultKey='')

    def run(self, payload, debug):
        try:
            utils = Utilities.Utilities()
            templates = DataFiller().findTemplates(basepath + '/templates/' + payload['reconName'])
            # cfs = customscripts.CustomFunctions.CustomFunctions(payload=payload)
            for template in templates:
                if 'REMARKS' in template:
                    with open(template) as f:
                        doc = json.load(f)
                    for data in doc:
                        df = utils.getValues(payload, data['source'])
                        if not df.empty:
                            df = prerecon.FilterExecutor().run(df, data['conditions'], payload=payload)
                            utils.setValues(payload, data['resultKey'], set_value=df)
        except Exception as e:
            payload['error'] = dict(elementName="AddPostMatchRemarks", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class ReferenceLoader(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ReferenceLoader"
        self.properties = dict(loadType="", source="", fileName="", feed_params=dict(), feedFilters=[],
                               resultkey="dataframe")

    def run(self, payload, debug):
        try:
            feedfac = prerecon.FeedLoaderFactory()
            instance = feedfac.getInstance(self.properties.get('loadType', ''))
            file_names = [basepath + file_name for file_name in self.properties["fileName"]]
            inst = instance.loadFile(file_names, self.properties.get('feed_params', dict()))
            if self.properties.get('feedFilters', []):
                inst = prerecon.FilterExecutor().run(inst, self.properties.get('feedFilters', []),
                                                           payload=payload)
            payload[self.properties["resultkey"]] = inst
        except Exception as e:
            payload['error'] = dict(elementName="ReferenceLoader", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class ValidateMasterDump(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "ValidateMasterDump"
        self.properties = dict(source="", masterType="", keyColumn=[], insertCols=[], resultKey='', filters=[])

    def run(self, payload, debug):
        try:
            util = Utilities.Utilities()
            master_dump = self.mclient['master_dumps']
            df = util.getValues(payload, self.properties['source']).copy()
            df['type'] = self.properties['masterType']
            df['reconName'] = payload['reconName']
            df['statementDate'] = payload['statementDate']
            df['dropOnRollback'] = self.properties.get('dropOnRollback', False)
            result_list = []

            # exclude transaction that need to participate in validation
            if 'filters' in self.properties.keys():
                df = prerecon.FilterExecutor().run(df, expressions=self.properties.get('filters', []),
                                                         payload=payload)

            if df.empty:
                pass
            else:
                insert_list = df[
                    self.properties['insertCols'] + ['reconName', 'statementDate', 'type', 'dropOnRollback']].to_dict(
                    orient='records')

                for insert in insert_list:
                    cursor = master_dump.find({key: insert[key] for key in self.properties.get('keyColumn', [])})
                    if cursor.count() > 0:
                        result_list.append(insert)
                    else:
                        insert["partnerId"] = "54619c820b1c8b1ff0166dfc"
                        insert["created"] = util.getUtcTime()
                        master_dump.insert(insert)

                if result_list:
                    result = pd.DataFrame(result_list)[self.properties['insertCols']]
                else:
                    result = pd.DataFrame(columns=self.properties['insertCols'])

                util.setValues(payload, ref=self.properties['resultKey'], set_value=result)
        except Exception as e:
            payload['error'] = dict(elementName="UpdateMasterDump", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class LoadExternalReport(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "LoadFile"
        self.name = "LoadExternalReport"
        self.properties = dict(reconName='')

    def run(self, payload, debug):
        try:
            filelist = list()
            feedfac = prerecon.FeedLoaderFactory()
            inst = feedfac.getInstance(self.properties.get('loadType', ''))
            mftpath = hashframe.config.get('mftpath')
            # feed_params = self.properties.get('feed_params', dict())
            # file=config.mftpath+os.sep+"{}".format(self.properties['reconType'])+payload['statementDate'].strftime('%d%m%Y')
            file = "{mftpath}/{reconName}/{stmtDate}/{filepath}".format(mftpath=mftpath,
                                                                        reconName=self.properties['reconName'],
                                                                        stmtDate=payload['statementDate'].strftime(
                                                                            '%d%m%Y'),
                                                                        filepath=self.properties['filepath'])
            filelist.append(file)
            inst = inst.loadFile(filelist, self.properties.get('feed_params', dict()))

            payload[self.properties['resultKey']] = inst

        except Exception as e:
            payload['error'] = dict(elementName="LoadExternalReport", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class DuplicateMatch(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "DuplicateMatch"
        col = dict(keyColumns=[], sumColumns=[], matchColumns=[])
        self.properties = dict(sources=[dict(source=None, columns=col, sourceTag="", subsetfilter=[])],
                               matchResult=None)

    def run(self, payload, debug):
        try:
            print("In Duplicate Match")
            result = {}
            remainder = []
            utils = Utilities.Utilities()
            for i in range(0, len(self.properties["sources"])):
                if "subsetfilter" in self.properties["sources"][i] and len(
                        self.properties["sources"][i]["subsetfilter"]) > 0:
                    source = self.properties["sources"][i]
                    data = utils.getValues(payload, source['source'])

                    data.reset_index(drop=True, inplace=True)
                    filtereddata = prerecon.FilterExecutor().run(data,
                                                                       self.properties["sources"][i]["subsetfilter"],
                                                                       payload, "Filter" + str(i))

                    remainingdata = data[~data.index.isin(filtereddata.index)]
                    remainder.append(remainingdata)
                    utils.setValues(payload, ref=source["source"], set_value=filtereddata)
                else:
                    remainder.append(pd.DataFrame())
            if len(self.properties["sources"]) == 1:
                return

            for i in range(0, len(self.properties["sources"]) - 1):
                leftsource = self.properties["sources"][i]
                leftcolumns = leftsource["columns"]
                for j in range(i + 1, len(self.properties["sources"])):
                    rightsource = self.properties["sources"][j]
                    rightcolumns = rightsource["columns"]
                    rightdata = utils.getValues(payload, rightsource['source'])

                    leftdata = utils.getValues(payload, leftsource['source'])

                    leftmatchColumns = leftcolumns.get('matchColumns', [])
                    rightmatchColumns = rightcolumns.get('matchColumns', [])

                    leftjson = leftdata.to_dict(orient='records', into=collections.OrderedDict())
                    rightjson = rightdata.to_dict(orient='records', into=collections.OrderedDict())

                    for x in leftjson:
                        for y in rightjson:
                            if leftsource["sourceTag"] + " Match" in y and y[leftsource["sourceTag"] + " Match"] == "MATCHED":
                                continue

                            matched = True
                            for idx in range(0, len(leftmatchColumns)):
                                if x[leftmatchColumns[idx]] != y[rightmatchColumns[idx]]:
                                    matched = False
                                    break

                            if matched:
                                x[rightsource["sourceTag"] + " Match"] = "MATCHED"
                                y[leftsource["sourceTag"] + " Match"] = "MATCHED"

                    payload[self.properties["sources"][i]["source"]] = pd.DataFrame.from_dict(leftjson)
                    payload[self.properties["sources"][j]["source"]] = pd.DataFrame.from_dict(rightjson)

            for i in range(0, len(self.properties["sources"])):
                tmp_df = payload[self.properties["sources"][i]["source"]]

                # set nan values to un-matched
                for col in tmp_df:
                    if ' Match' in col:
                        tmp_df.loc[tmp_df[col].isnull(), col] = 'UNMATCHED'

                # tmp_df contains match columns(<src> Match), join_axes on tmp_df to retain columns
                # else if tmp_df is empty join_axes join on remainder else data frame becomes empty if done on tmp_df
                result[self.properties["sources"][i]["sourceTag"]] = pd.concat([tmp_df, remainder[i]],
                                                                               join_axes=[remainder[i].columns
                                                                                          if tmp_df.empty
                                                                                          else tmp_df.columns]
                                                                               ).reset_index(drop=True)

            # Avoid over-writing of existing data
            if self.properties['matchResult'] in payload.keys():
                for key, value in result.items():
                    payload[self.properties['matchResult']][key] = value
            else:
                payload[self.properties['matchResult']] = result
        except Exception as e:
            payload['error'] = dict(elementName="DuplicateMatch", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())


class MergeAndCompare(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "MergeAndCompare"
        col = dict(keyColumns=[], sumColumns=[], matchColumns=[])
        self.properties = dict(sources=[dict(source=None, columns=col, sourceTag="")],
                               matchResult=None)

    def run(self, payload, debug):
        print("In MergeAndCompare")
        result = {}
        remainder = []
        if len(self.properties["sources"]) == 1:
            return
        sourcedict = {}
        duplicates = {}
        utils = Utilities.Utilities()
        for i in range(0, len(self.properties["sources"])):
            source = self.properties["sources"][i]
            columns = source["columns"]
            fields = columns.get("keyColumns", [])
            data = utils.getValues(payload, source['source'])
            data = data.fillna("")
            for x in data.columns:
                if x in ['STATEMENT_DATE']:
                    continue
                else:
                    data[x] = data[x].astype(str)

            datalist = data.to_dict(orient="records")
            sourcedict[source["source"]] = {}
            duplicates[source["source"]] = []
            for x in datalist:
                keyval = ""
                for y in fields:
                    if len(keyval) > 0:
                        keyval += ":" + str(x[y])
                    else:
                        keyval = str(x[y])
                if keyval in sourcedict[source["source"]]:
                    duplicates[source["source"]].append(x)
                else:
                    sourcedict[source["source"]][keyval] = x
        for i in range(0, len(self.properties["sources"]) - 1):
            leftsource = self.properties["sources"][i]
            leftcolumns = leftsource["columns"]
            leftdata = sourcedict[leftsource['source']]
            for j in range(i + 1, len(self.properties["sources"])):
                rightsource = self.properties["sources"][j]
                rightcolumns = rightsource["columns"]
                rightdata = sourcedict[rightsource['source']]
                leftmatchcolumns = leftcolumns.get("matchColumns", [])
                rightmatchcolumns = rightcolumns.get("matchColumns", [])

                for key in leftdata.keys():
                    if key in rightdata:
                        leftrow = leftdata[key]
                        if type(leftrow) == str:
                            continue
                        leftrow[rightsource['sourceTag'] + " Matched Columns"] = ""
                        leftrow[rightsource['sourceTag'] + " UnMatched Columns"] = ""
                        rightrow = rightdata[key]
                        rightrow[leftsource['sourceTag'] + " Matched Columns"] = ""
                        rightrow[leftsource['sourceTag'] + " UnMatched Columns"] = ""
                        for i in range(0, len(leftmatchcolumns)):
                            if leftmatchcolumns[i] == '' or rightmatchcolumns[i] == '':
                                continue
                            elif str(leftrow[leftmatchcolumns[i]]).strip() == str(
                                    rightrow[rightmatchcolumns[i]]).strip():
                                leftrow[rightsource['sourceTag'] + " Matched Columns"] += "," + rightmatchcolumns[i]
                                rightrow[leftsource['sourceTag'] + " Matched Columns"] += "," + leftmatchcolumns[i]
                            else:
                                if not str(leftrow[leftmatchcolumns[i]]).strip():
                                    if not str(rightrow[rightmatchcolumns[i]]).strip():
                                        # leftrow[leftmatchcolumns[i]] = '----'
                                        leftrow[rightsource['sourceTag'] + " UnMatched Columns"] += rightmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    '----' + " not same as " + \
                                                                                                    leftmatchcolumns[
                                                                                                        i] + "with value " + '----' + ","
                                    else:
                                        leftrow[rightsource['sourceTag'] + " UnMatched Columns"] += rightmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    rightrow[
                                                                                                        rightmatchcolumns[
                                                                                                            i]] + " not same as " + \
                                                                                                    leftmatchcolumns[
                                                                                                        i] + "with value " + '----' + ","
                                else:
                                    if not str(rightrow[rightmatchcolumns[i]]).strip():
                                        leftrow[rightsource['sourceTag'] + " UnMatched Columns"] += rightmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    '----' + " not same as " + \
                                                                                                    leftmatchcolumns[
                                                                                                        i] + "with value " + \
                                                                                                    leftrow[
                                                                                                        leftmatchcolumns[
                                                                                                            i]] + ","

                                if not str(rightrow[rightmatchcolumns[i]]).strip():
                                    if not str(leftrow[leftmatchcolumns[i]]).strip():
                                        # rightrow[rightmatchcolumns[i]]='----'
                                        rightrow[leftsource['sourceTag'] + " UnMatched Columns"] += leftmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    '----' + "not same as " + \
                                                                                                    rightmatchcolumns[
                                                                                                        i] + "with value " + '----' + ","
                                    else:
                                        rightrow[leftsource['sourceTag'] + " UnMatched Columns"] += leftmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    leftrow[
                                                                                                        leftmatchcolumns[
                                                                                                            i]] + "not same as " + \
                                                                                                    rightmatchcolumns[
                                                                                                        i] + "with value " + '----' + ","
                                else:
                                    if not str(leftrow[leftmatchcolumns[i]]).strip():
                                        rightrow[leftsource['sourceTag'] + " UnMatched Columns"] += leftmatchcolumns[
                                                                                                        i] + " with value " + \
                                                                                                    '----' + "not same as " + \
                                                                                                    rightmatchcolumns[
                                                                                                        i] + "with value " + \
                                                                                                    rightrow[
                                                                                                        rightmatchcolumns[
                                                                                                            i]] + ","

                                leftrow[rightsource['sourceTag'] + " UnMatched Columns"] += rightmatchcolumns[
                                                                                                i] + " with value " + \
                                                                                            rightrow[rightmatchcolumns[
                                                                                                i]] + " not same as " + \
                                                                                            leftmatchcolumns[
                                                                                                i] + "with value " + \
                                                                                            leftrow[leftmatchcolumns[
                                                                                                i]] + ","
                                rightrow[leftsource['sourceTag'] + " UnMatched Columns"] += leftmatchcolumns[
                                                                                                i] + " with value " + \
                                                                                            leftrow[leftmatchcolumns[
                                                                                                i]] + "not same as " + \
                                                                                            rightmatchcolumns[
                                                                                                i] + "with value " + \
                                                                                            rightrow[rightmatchcolumns[
                                                                                                i]] + ","
                    else:
                        leftdata[key][rightsource['source'] + " Missing"] = "True"
                        # rightdata[key][leftsource['source']+ " Missing"]="True"

                sourcedict[leftsource['source']] = leftdata
                sourcedict[rightsource['source']] = rightdata

        for i in range(0, len(self.properties["sources"])):
            result[self.properties["sources"][i]["sourceTag"]] = pd.DataFrame(
                list(sourcedict[self.properties["sources"][i]["source"]].values()))
            payload['duplicateStore'] = {}
            for key in duplicates.keys():
                payload['duplicateStore'][key + " duplicates"] = pd.DataFrame(duplicates[key])

        payload[self.properties['matchResult']] = result


class DataFiller(FlowElement):
    def __init__(self):
        self.type = "DataFiller"
        self.name = "DataFiller"
        self.properties = dict()

    def run(self, payload, debug):
        try:
            templates = self.findTemplates(config.basepath + '/templates/' + payload['reconName'])
            cfs = customscripts.CustomFunctions.CustomFunctions(payload=payload)
            if len(templates) > 1:
                temp1 = [template.split('_')[-1].split('.')[0] if '_' in template else template for template in
                                 templates]
                templates = [templates[i[0]] for i in sorted(enumerate(temp1), key=lambda x: x[1])]

            for template in templates:
                if 'filter' in template:
                    exec('cfs.filterExecutor(template, payload)')
                    continue
                if 'REMARKS' not in template:
                    exec('cfs.' + template.split('.')[1] + 'ReportGenerator(template,payload)')
            if 'custom_reports' in payload and len(payload['custom_reports']) == 0:
                del payload['custom_reports']
        except Exception as e:
            print(traceback.format_exc())
            payload['error'] = dict(elementName="DataFiller", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())

    def findTemplates(self, path):
        files = []
        for root, directories, filenames in os.walk(path):
            for filename in filenames:
                files.append(os.path.join(root, filename))
        return files


class MailSender(FlowElement):
    def __init__(self):
        self.type = "MailSender"
        self.name = "MailSender"
        self.properties = dict()
        self.mclient = pymongo.MongoClient(mongohost)[dbName]
        

    def run(self, payload, debug):
        # returning here to test the new Notifier class
        return
        try:
            mailsettings = {}
            ins = hashframe.ElasticCollection(indexName=hashframe.config.get('dbName'))
            query = {'query': {'bool': {'must': [{'match': {'family.keyword': "integrations"}}, {'match': {'species.keyword': "ticketing"}}, {'match': {'reconId.keyword': str(payload['reconId'])}}]}}}
            status, integration_data = ins.get_all(query)
            if not status or not integration_data.get('data'):
                # no integration data or some read error. Set default mail settings
                # mailsettings = self.mclient['emailsettings'].find_one()
                mailsettings = {}
            notification_method = ''
            for integration in integration_data.get('data', []):
                notification_method = integration.get('product', '')
                cred_id = integration.get('credId')
                status, creds = credentials.Credentials().getCredentials(notification_method, keyid=cred_id)
                if not status or not creds.get('params'):
                    logger.error("Unable to find the credentials")
                    continue
                mailsettings = creds.get('params')
                if mailsettings:
                    break
            logger.info("Notification method and mail settings: %s %s" % (notification_method, mailsettings))
            # if not mailsettings:
            #     mailsettings = self.mclient['emailsettings'].find_one()
            (summarymailstatus,summarymailresp)=self.summaryMail(mailsettings,payload,notification_method)
            mailDetails = list(self.mclient['automailer'].find({"RECON_ID": payload['reconId']}))
            for maildetail in mailDetails:
                print ("MAIL DEATAILSSSS %s"%maildetail)
                if maildetail and maildetail['autoTrigger']:
                    (automailstatus,automailresp)=self.automail(mailsettings,maildetail,payload,notification_method)
        except Exception as e:
            print(traceback.format_exc())
            payload['error'] = dict(elementName="MailSender", type="critical", exception=str(e),
                                    traceback=traceback.format_exc())
        
    def summaryMail(self,mailsettings,payload,notification_method): 
        if mailsettings.get('sendSummaryMail',''):
            summarysubject = payload['reconName'] + ' has executed successfully'
            users = mailsettings['SUMMARY_EMAIL_RECIPIENTS']
            if ('reconSummary' in payload.keys()) and (not payload['reconSummary'].empty):
                data = payload['reconSummary'].copy()
                info={
                        "reconName" : payload["reconName"],
                        "reconId":payload['reconId'],
                        "exeId":payload['reconExecutionId'],
                        "stmtDate":payload['statementDate'].strftime('%Y%m%d'),
                        "data":data
                    }
                body = self.renderTemplate('IDFC_mail_templates/summarytemplate.html',info)
                date = payload['statementDate'].strftime('%d%m%Y')
                outPath = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', payload['reconId'],date)
                if os.path.exists(outPath):
                    path = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', payload['reconId'])
                    date = payload['statementDate'].strftime('%d%m%Y')
                    # zipObj = ZipFile(path + '/' + payload['reconName'] + '-' + date + '.zip', 'w')
                    # retval = os.getcwd()
                    # os.chdir(outPath)
                    # for file in os.listdir(outPath):
                    #     zipObj.write(file)
                    # zipObj.close()
                    # os.chdir(retval)
                    # (st,msg)=mailApi.sendemail(summarysubject, body,users,attachFiles=[path+'/'+payload['reconName']+'-'+date+'.zip'],isHtml=True,mailsettings= mailsettings)
                    if notification_method == 'sendgrid':
                        status, resp = sendgridApi.sendemail(summarysubject, body,users,attachFiles=[],isHtml=True,mailsettings= mailsettings)
                    else:
                        (st,msg)=mailApi.sendemail(summarysubject, body,users,attachFiles=[],isHtml=True,mailsettings= mailsettings)
                    return st,msg
                else:
                    if notification_method == 'sendgrid':
                        status, resp = sendgridApi.sendemail(summarysubject, body,users,isHtml=True,mailsettings= mailsettings)
                    else:
                        (st,msg)=mailApi.sendemail(summarysubject, body,users,isHtml=True,mailsettings= mailsettings)
                    return st,msg
            else:
                return False,'No data to send mail'
        else:
            return False, "Summary mail not enabled."

    def renderTemplate(self,filename, data):
        with open(filename, 'r') as f:
            html_string = f.read()
        j2_template = Template(html_string)
        body=j2_template.render(data)
        return body


    def automail(self,mailsettings,maildetail, payload,notification_method):
        
        #Before_Filter=[]
        #for i in payload['summarybeforefilter']:
         #   k,v=list(i.items())[0]
          #  query = {"_id": bson.ObjectId(k)}
         #   a=self.mclient['sourceReference'].find_one(query)
          #  if a:
           #     payload['reconSummary']['Source'].to_list()
            #    if a['source'] in payload['reconSummary']['Source'].to_list():
             #       Before_Filter.append(v)
     #   payload['reconSummary']['Before_Filter']=Before_Filter
      #  print(payload['reconSummary'])
      #  print(payload['reconSummary']['Before_Filter'])
       # payload['reconSummary']['Matched Count']=payload['reconSummary']['Matched Count'].astype('int64')
     #   payload['reconSummary']['UnMatched Count']=payload['reconSummary']['UnMatched Count'].astype('int64')
        #payload['reconSummary']['UnMatched Amount']=payload['reconSummary']['UnMatched Amount'].astype('float')
      #  payload['reconSummary']['UnMatched Amount'].to_list()
        payload['reconSummary']['UnMatched Amount']=payload['reconSummary']['UnMatched Amount'].apply(lambda x: '%.3f' % x)
       # print(payload['reconSummary']['Execution Date Time'])
       # print(type(payload['reconSummary']['Execution Date Time']))
        #exit()
        #payload['reconSummary']['UnMatched Amount']=float(payload['reconSummary']['UnMatched Amount'])
       # payload['reconSummary']['After Filter'] =payload['reconSummary']['Matched Count']+payload['reconSummary']['UnMatched Count']
       # print(payload['reconSummary']['After Filter'])
        #exit()
        stmtDate = payload['statementDate'].strftime("%d%m%Y")
        outputPath = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', payload['reconId'], stmtDate)
        reportdetails = self.mclient['report_data'].find_one({"reconId": payload['reconId']})
        attachfile = ''
        if 'subRecon' in maildetail.keys():
            attachfile=outputPath+'/'+maildetail['subRecon']+'.xlsx'
        elif reportdetails:
            print(outputPath+'/'+reportdetails['outPut']+'.xlsx')
            attachfile=outputPath+'/'+reportdetails['outPut']+'.xlsx'
        subject = 'Daily Recon Job Summary - %s' % payload['statementDate'].strftime("%d-%m-%Y")
        # body = self.read_template('template.html')
        summary=self.mclient['recon_summary'].find_one({"reconId": payload['reconId']},sort=[('reconExecutionId', -1)])
        if ('Glsummary' in summary.keys()) and ('subRecon' in maildetail):
            for gldetails in summary['Glsummary']:
                if gldetails['GLNAME']==maildetail['subRecon']:
                    summary=gldetails
        #body = mailApi.read_template('IDFC_mail_templates/template.html',{'Recon_Name':payload['reconName'],'Id':payload['reconId'],
         #           'date':payload['statementDate'].strftime("%d-%m-%Y"),'DCount':summary['Drcount'],
          #          'DAmt':summary['DrAmount'],'CCount':summary['Crcount'],'CAmt':summary['CrAmount'],'MaxAge':'1'})
        totalmatchcount=0
        for i in payload['reconSummary']['Matched Count'].to_list():
            totalmatchcount += i
        totalunmatchcount=0
        for i in payload['reconSummary']['UnMatched Count'].to_list():
            totalunmatchcount += i
        #exit()
        body=mailApi.read_template('sampletesttemplate.html',{'reconName':payload['reconName'],'reconId':payload['reconId']
            ,'executionId':payload['reconExecutionId'],'stmtdate':payload['statementDate'],'tmc':totalmatchcount,'tumc':totalunmatchcount,'data':payload['reconSummary']})

        users = []
        userslist = maildetail['levels'][0]
        users.append(userslist['mailTo'])
        users.append(userslist['cc'])
        mailsettings['sendSummaryMail'] = False
        if attachfile:
            if os.path.exists(attachfile):
                if notification_method == 'sendgrid':
                    status, resp = sendgridApi.sendemail(subject, body,users,attachFiles=[attachfile],isHtml=True,mailsettings= mailsettings)
                else:
                    (st,msg)=mailApi.sendemail(subject, body, users, attachFiles=[attachfile], isHtml=True,
                                        mailsettings= mailsettings)
                return st,msg
        else:
            if notification_method == 'sendgrid':
                    status, resp = sendgridApi.sendemail(subject, body,users,isHtml=True,mailsettings= mailsettings)
            else:
                (st,msg)=mailApi.sendemail(subject, body, users, isHtml=True,mailsettings=mailsettings)
            return st,msg

        
class Notifier(FlowElement):
    def __init__(self):
        FlowElement.__init__(self)
        self.type = "Notifier"
        self.name = "Notifier"
        self.properties = dict()
        self.elastic_ins = hashframe.ElasticCollection(indexName=hashframe.config.get('dbName'))
        self.mclient = pymongo.MongoClient(mongohost)[dbName]

    def _get_integrations(self, reconId):
        query = {'query': {'bool': {'must': [{'match': {'family.keyword': "integrations"}}, {'match': {'species.keyword': "ticketing"}}, {'match': {'reconId.keyword': str(reconId)}}]}}}
        status, integration_data = self.elastic_ins.get_all(query)
        return status, integration_data

    def _get_recepients(self, reconId):
        """
        get the mail recepients for that recon ID

        Parameters
        ----------
        reconId : str
            Recon ID

        Returns
        ----------
        dict
            dict containing comma-separated "to_users" and "cc_users"
            e.g: {"to_users": "x@example.com,y@example.com"}
        """
        to_users = ""
        cc_users = ""
        # TODO: change the function to obtain the mail recepients from opendistro config for the recon ID
        automailer_details = list(self.mclient['automailer'].find({"RECON_ID": reconId}))
        for item in automailer_details:
            levels = item.get('levels', [])
            for level in levels:
                if level.get('escLevel', '') != "Level 1":
                    continue
                if level.get('mailTo') not in to_users:
                    to_users = level.get('mailTo')
                if level.get('cc') not in cc_users:  
                    cc_users = level.get('cc')
        return {"to_users": to_users, "cc_users": cc_users}

    def email_notify(self, data, settings={}, default=False):
        """
        email notify method implementation

        Parameters
        ----------
        data: dict
            Notification data
        settings: dict, default={}
            Settings to be used. Recepients information to be passed here
        default: bool, default=False
            Default settings will be applied if True

        Returns
        ----------
        (bool, str):
            Status of the operation and a message
        """
        template_name = settings.get("template_name", "sampletesttemplate.html")
        mail_settings = None if default else settings
        to_users = settings.get('to_users', '')
        cc_users = settings.get('cc_users', '')
        recepients = []
        if isinstance(to_users, str):
            to_users = to_users.split(",")
        if isinstance(cc_users, str):
            cc_users = cc_users.split(",")
        # create a non-duplicate list of users
        recepients = to_users + list(set(cc_users) - set(to_users))
        body = mailApi.read_template(template_name, data)
        subject = f"Execution Summary for Recon - {data.get('reconName')}"

        return mailApi.sendemail(subject, body, toEmail=recepients, mailsettings=mail_settings, isHtml=True)


    def notify(self, notify_type, notify_settings, notify_data, default=False):
        """
        Notify using the type and setting information.

        Parameters
        ----------
        notify_type : str
            Notification type. Possible values: 'email', 'msteams'
        notify_settings : dict
            The settings required by the notification type
        notify_data : dict
            The data to be used to notify
        default : bool, default=False
            If set, the default notification type and settings will be used

        Returns
        -------
        (bool, str):
            Status of the operation and a message

        """
        if 'email' in str(notify_type).lower():
            status, response = self.email_notify(notify_data, settings=notify_settings, default=default)
            if status:
                logger.info("Notify response: %s" % response)
                return True, "Notified"
            else:
                logger.error("Notification could not be sent. Error: %s" % response)
                return False, "Notify failed"
        else:
            return False, f"Notification type - {notify_type} - is not supported"
             # TODO: implement the notify logic for each integration/other notification type

    def run(self, payload, debug):
        default_notification_types = ['email']
        notification_details = {}
        # get the available notification methods/integrations for the recon
        status, integration_data = self._get_integrations(str(payload.get('reconId', '')))
        if not status or not integration_data:
            logger.error("Unable to get the integration data for recon: %s" % payload.get('reconId', ''))
            integration_data = {}
        for integration in integration_data.get('data', []):
            notification_method = integration.get('product', '')
            # restrict notification types other than email
            if not notification_method in default_notification_types:
                logger.info("Notification method %s is not a default notification type; skipping" % notification_method)
                continue
            cred_id = integration.get('credId')
            status, creds = credentials.Credentials().getCredentials(notification_method, keyid=cred_id)
            if not status or not creds.get('params'):
                logger.error("Unable to find the credentials")
                continue
            notification_details[notification_method] = creds.get('params') # example: {'email': <email params>, 'msteams': <teams params>}

        # data needed to fill in the template
        try:
            totalmatchcount = len(payload['reconSummary']['Matched Count'].to_list())
        except Exception as e:
            logger.error("Total match count calculation error: %s" % e)
            totalmatchcount = 0
        try:
            totalunmatchcount = len(payload['reconSummary']['UnMatched Count'].to_list())
        except Exception as e:
            logger.error("Total unmatch count calculation error: %s" % e)
            totalunmatchcount = 0

        notify_data = {
            "reconName": payload.get('reconName', ''),
            "reconId": payload.get('reconId', ''),
            "executionId": payload.get('reconExecutionId', ''),
            "stmtdate": payload.get('statementDate', ''),
            "tmc": totalmatchcount,
            "tumc": totalunmatchcount,
            "data": payload.get('reconSummary')
        }

        logger.info("Notify data: %s" % notify_data)

        if not notification_details:
            notification_method = 'email'
            logger.error("No notification settings found. Selecting default notification.")
            # get the 'recepients' from notification settings
            recepients = self._get_recepients(payload.get('reconId', ''))
            status, response = self.notify(notification_method, notify_settings=recepients, notify_data=notify_data, default=True)
            logger.info("default notify response: %s" % response)

        else:
            # n_type: notification type; n_params: notification parameters
            for n_type, n_params in notification_details.items():
                logger.info("Notify type: %s" % n_type)
                status, response = self.notify(notify_type=n_type, notify_settings=n_params, notify_data=notify_data)
                logger.info("Notify response: %s" % response)

