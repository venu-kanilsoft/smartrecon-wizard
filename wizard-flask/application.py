import hashframe
logr = hashframe.logger.Logger.getInstance("application")

import os
import re
import csv
import sys
import copy
import bson
import uuid
import json
import flask
import tabula
import pandas
import shutil
import hashlib
import zipfile
import pymongo
import datetime
import prerecon
import requests
import traceback
import webbrowser
import subprocess
import AesEncrypt
import numpy as np
import UserManagement
from bson.son import SON
from pandas.api.types import *
# from DBconnection import MysqlConnection
sys.path.append("/opt/ngerecon/smartrecon/reconengine/scripts")
import FlowElements


class ReconLicense(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ReconLicense, self).__init__("reconlicense", hideFields)

    def getReconLicense(self, reconName):
        doc = self.find_one({'reconName': reconName})
        return True, doc


class ReconExecDetailsLog(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ReconExecDetailsLog, self).__init__("recon_execution_details_log", hideFields)

    def getLatestExeDetails(self, reconId):
        doc = ReconExecDetailsLog().find_one({'reconName': reconId, 'jobStatus': 'Success'},
                                             sort=[('reconExecutionId', -1)])
        return True, doc

    def getMaxReconExecutionDoc(self, recon_names=None):
        pipeline = [{'$match': {'reconName': {'$in': recon_names or []}}},
                    {'$group': {'_id': '$reconName', 'executionId': {'$max': '$reconExecutionId'}}},
                    {"$sort": SON([("_id", -1)])}]

        agg_results = ReconExecDetailsLog().aggregate(pipeline=pipeline)
        filters = []
        if agg_results is not None:
            filters = [x['executionId'] for x in agg_results]

        return ReconExecDetailsLog().find({'reconExecutionId': {'$in': filters}})

    def rollbackRecon(self, id, query):
        date = datetime.datetime.strptime(query['statementDate'], '%d-%m-%Y')

        doc = ReconExecDetailsLog().find(
            {'reconName': query['reconName'], 'jobStatus': 'Success', 'statementDate': {'$gte': date}})

        if doc.count() == 0:
            return False, "No Previous data found."

        li = [d['statementDate'].strftime('%d%m%Y') for d in doc]
        mft_path = hashframe.config.get('mftpath') + '/%s/' % query['reconName']
        for i in li:
            path = mft_path + i
            shutil.rmtree(path, ignore_errors=True)

        logr.info("Rollback Records for recon %s " % query['reconName'])
        ReconExecDetailsLog().remove(
            {'reconName': query['reconName'], 'statementDate': {'$gte': date}}, multi=True)
        ReconSummary().remove({'reconName': query['reconName'], 'statementDate': {'$gte': date}}, multi=True)
        CustomReport().remove({'reconName': query['reconName'], 'statementDate': {'$gte': date}}, multi=True)
        MasterDumps().remove({'reconName': query['reconName'], 'statementDate': {'$gte': date}}, multi=True)
        return True, 'Rollback successful.'

    def get_latest_execution_details(self, id):
        assigned_recons = flask.session['sessionData'].get('assignedRecons', [])
        _, recons = Recons().getAll({"condition": {'reconName': {'$in': assigned_recons}}}, limit=100)

        if recons['total'] == 0:
            return False, 'No Recon Allocated.'

        recon_exec = list(self.getMaxReconExecutionDoc(assigned_recons))
        if recon_exec:
            for _exec in recon_exec:
                _exec['statementDate'] = _exec['statementDate'].strftime('%d-%m-%Y')

            recon_exec = {x['reconName']: x for x in recon_exec}
            for x in recons['data']:
                x.update(recon_exec.get(x['reconName'], {}))

        return True, {'data': recons['data'], 'total': len(recons['data'])}


class MasterDumps(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(MasterDumps, self).__init__("master_dumps", hideFields, tasks=tasks)


class SourceData(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(SourceData, self).__init__('source_data', hideFields, tasks=tasks)

    def create(self, doc):
        if 'id' in doc:
            doc['_id'] = bson.ObjectId(doc['id'])
            del doc['id']
        return super(SourceData, self).create(doc)

    def get_all(self, query={}, skip=0, limit=10, orderBy=[], fields=None):
        if 'skip' in query:
            skip = query['skip']
            del query['skip']
        if 'limit' in query:
            limit = query['limit']
            del query['limit']
        # if 'orderBy' in query:
        #     orderBy = query['orderBy'][0]
        #     del query['orderBy']
        return super(SourceData, self).get_all(query, skip, limit, orderBy, fields)

    def deleteData(self, condition):
        # Delete all the sources used otherwise source Data can't be deleted
        if len(list(SourceReference().find({'sourceId': condition}))):
            return False, 'Delete the source used in recons and try again'

        delpath = os.path.join(hashframe.config.get('mftpath'), 'sources', condition)
        if os.path.exists(delpath):
            shutil.rmtree(delpath)

        return super(SourceData, self).delete(condition)


class MasterData(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        self.sourceref = SourceReference()
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(MasterData, self).__init__("master_data", hideFields, tasks=tasks)

    def create(self, doc):
        if 'id' in doc:
            doc['_id'] = bson.ObjectId(doc['id'])
            del doc['id']
        return super(MasterData, self).create(doc)

    def saveSourceDetails(self, dummy, query, checkFileProperty=True, deriveColumn=False):
        try:
            columns = []
            mftPath = os.path.join(hashframe.config.get('mftpath'))
            filename = query.get('fileName', '')
            master_id = query.get('master_id', '')
            print(mftPath, filename, master_id)
            filepath = os.path.join(mftPath, 'masterdata', master_id, filename)

            if checkFileProperty:
                status, doc = self.sourceref.getSourceProperties(filepath)
                print ('**'*100)
                print (status)
                print (doc)
                if status and doc:
                    print ('@'*10)
                    data = {'delimiter': doc['delimiter'], 'fileName': filename,
                            'loadType': doc['loadType'], 'skiprows': query.get('skipRows', 0),
                            'skipfooter': query.get('skipfooter', 0),
                            'filePattern': doc['filePattern'], 'fileExtension': doc['fileExtension']}
                    data['filters'] = []
                    data['derivedColumns'] = []
                    data['sourceType'] = "masterdata"
                    data['source'] = query.get('source', '')
                    data['master_id'] = query.get('master_id', '')
                else:
                    return False, "Unable to get file properties"
            else:
                # Properties of file will be in Query
                data = copy.deepcopy(query)

            loaderObj = None
            loadername = ''
            fileloadmap = hashframe.config.get('fileproperties')
            fn, fileextention = os.path.splitext(filename)
            fileextention = fileextention.strip('.')
            for extname, extdata in fileloadmap.items():
                extfiletypes = extdata.get('types', [])
                if fileextention in extfiletypes:
                    loadername = extname + "Loader"
                    loaderObj = eval('prerecon.' + loadername)()
                    break

            if not loaderObj:
                return False, "Unable to find loader to load data"
            if loadername == 'PDFLoader':
               tables = tabula.read_pdf(filepath, pages=1, multiple_tables=True)
               status = True
               loadedData = pandas.DataFrame(tables[0])
            else:
                status, loadedData = loaderObj.loadFile(filepath, params={'loadtype': 'initial'})
            if not status:
                return False, loadedData

            for col in loadedData.columns:
                columns.append({'fileColumn': col, 'dataType': 'str', 'required': True, 'datePattern': '',
                                'position': loadedData.columns.get_loc(col) + 1, 'UIDisplayName': col})
            columns = self.sourceref.getColumnType(loadedData)

            if query.get('feedDetails'):
                data['feedDetails'] = query['feedDetails']
            else:
                data['feedDetails'] = columns

            # Condition to save Source Details or not
            data['filters'] = query.get('filters', [])
            data['derivedColumns'] = query.get('derivedColumns', [])
            data['saveSourceDetails'] = query.get('saveSourceDetails', True)
            # saving the feed details
            self.saveMasterFeedDetails(data, deriveColumn)

            # Delete _id in data to return
            if '_id' in data:
                del data['_id']
            loadedData = loadedData.fillna('0')
            loadedData = loadedData[0:500]
            data['data'] = loadedData.to_dict(orient='records')
            data['data'] = json.dumps(data['data'], default=self.sourceref.myConverter)

            return True, data
        except Exception as e:
            print("Exception:%s" % e)
            print(traceback.print_exc())
            return False, 'Error in saving source details'

    def saveMasterFeedDetails(self, query, derivedColumn=False):
        feedBackUp = query.copy()

        # Find existing Feed For source
        feed = self.sourceref.find_one({'sourceType': 'masterdata', 'master_id': feedBackUp.get('master_id', '')})
        if feed:
            # Function called From derivedColumns Function
            if derivedColumn:
                feedBackUp['feedDetails'] = feed['feedDetails']
                feedBackUp['filters'] = query['filters']
                feed['filters'] = query['filters']
                feedBackUp['derivedColumns'] = query['derivedColumns']
                feed['derivedColumns'] = query['derivedColumns']

            # Function will be called from loadSampleFile or while Uploading sampleFile
            if query['saveSourceDetails'] is False:
                if 'saveSourceDetails' in feed.keys():
                    del feedBackUp['saveSourceDetails']
                if 'fileName' in query:
                    feed['fileName'] = query['fileName']
                    status, doc = self.sourceref.modify(feed['_id'], feed)
                return True, ''

            if 'saveSourceDetails' in feedBackUp.keys():
                del feedBackUp['saveSourceDetails']

            # Modify the existing FeedDef with updated Details
            status, doc = self.sourceref.modify(feed['_id'], feedBackUp)
        else:
            if 'saveSourceDetails' in feedBackUp.keys():
                del feedBackUp['saveSourceDetails']
            print ("4$$$$$")
            print (feedBackUp)
            self.sourceref.save(feedBackUp)
            return True, ''

    def loadSampleFile(self, id, query):
        doc = self.sourceref.find_one({"sourceType" : "masterdata", 'master_id': query['source_id']})
        if doc is None:
            return False, 'Source not yet available'
        doc['saveSourceDetails'] = False

        if doc and 'fileName' in doc:
            status, data = self.saveSourceDetails('dummy', doc, checkFileProperty=False)
            if not status:
                doc['fileLoaded'] = False
                doc['msg'] = data
                return True, doc
            data['feedDetails'] = doc['feedDetails']
            data['fileLoaded'] = True
            data['sourceReferenceId'] = doc['_id']
            return status, data
        else:
            doc['msg'] = 'Please Upload Sample File'
            doc['fileLoaded'] = False
            return True, doc

    def deleteSource(self, id, query):
        query['sourceType'] = 'masterdata'
        status, data = self.sourceref.delete(query)
        if status:
            return super(MasterData, self).delete(query.get('master_id', ''))
        else:
            return False, 'Failed to delete master data'


#  store Column DataTypes of Each Sources of all Recons
class ColumnDataTypes(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ColumnDataTypes, self).__init__("columnDtypes", hideFields)

    def getColumnDataTypes(self, reconId, source):
        doc = ColumnDataTypes().find_one({'reconName': reconId, 'source': source})
        return doc


#  store Recons Details from settings tab
class CustomReport(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(CustomReport, self).__init__("custom_reports", hideFields)

    def create(self, doc):
        (status, custom_report) = super(CustomReport, self).create(doc)
        return status, custom_report

    def getDailySettlementRpt(self, id, query):
        try:
            query['statementDate'] = datetime.datetime.strptime(query['statementDate'], '%Y-%m-%d')
            print({'statementDate': query['statementDate'], "reportName": query["reportType"]})
            aqqData = pandas.DataFrame()
            issData = pandas.DataFrame()
            # Get Aqquirer Data

            status, data = CustomReport().get(
                {'statementDate': query['statementDate'], "reportName": 'remmiter', 'reconName': 'IMPS_OUTWARD'})

            if status:
                aqqData = pandas.DataFrame(data['data'])
                del aqqData['Remmiter P2A-08#Cycle']
                col = {}
                for i in aqqData.columns:
                    if '#' in i:
                        if i.split('#')[1] not in ['Debit', 'Credit', 'Cycle']:
                            col[i] = i.split('#')[1] + 'aqqCol'
                        else:
                            col[i] = i.split('#')[1]
                aqqData.rename(columns=col, inplace=True)
                # aqqData['CYCLE'] = aqqData['FEED_FILE_NAME'].str.split('_').str[1].str[:2]
                # del aqqData['FEED_FILE_NAME']

            # Get Issuer Data
            status, data = CustomReport().get(
                {'statementDate': query['statementDate'], "reportName": 'beneficiary', 'reconName': 'IMPS_INWARD'})

            if status:
                issData = pandas.DataFrame(data['data'])
                del issData["Beneficiary P2A-08#Cycle"]
                col1 = {}
                for i in issData.columns:
                    if '#' in i:
                        if i.split('#')[1] not in ['Debit', 'Credit', 'Cycle']:
                            col1[i] = i.split('#')[1] + 'issCol'
                        else:
                            col1[i] = i.split('#')[1]
                issData.rename(columns=col1, inplace=True)
                # del issData['FEED_FILE_NAME']

            if len(aqqData) or len(issData):
                df = pandas.concat([aqqData, issData], axis=1)
                df['REMITTER'] = False
                df['BENEFICIARY'] = False
                df.loc[df['Debit'] == df['remitter_sub_totalaqqCol'], 'REMITTER'] = True
                df.loc[df['Credit'] == df['beneficiary_sub_totalissCol'], 'BENEFICIARY'] = True

                doc = df.to_dict(orient='records')
                return True, df.to_dict(orient='records')
            else:
                return True, {}
        except Exception as e:
            print(e)
            print(traceback.format_exc())


#  store Recons Details from settings tab (all in MongoDB; Elasticsearch removed)
class Recons(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(Recons, self).__init__("recons", hideFields, tasks=tasks)

    def create(self, doc):
        if 'id' in doc:
            doc['reconId'] = str(doc['id'])
            doc['_id'] = bson.ObjectId(doc['id'])
            del doc['id']

        return super(Recons, self).create(doc)

    def modify(self, condition, doc, multi=False):
        # updating recon
        doc['reconId'] = condition
        (status, recondoc) = super(Recons, self).modify(condition, doc)

        # generating display columns
        # if status:
        #     self.generateDisplayColumns(doc.get('reconId', ''))
        return status, recondoc

    def processRecon(self, recon_id):
        # Resolve recon: API may pass Mongo _id or string reconId
        recondata = None
        if recon_id and bson.objectid.ObjectId.is_valid(str(recon_id)):
            recondata = self.find_one({'_id': bson.ObjectId(recon_id)})
        if recondata is None:
            recondata = self.find_one({'reconId': recon_id})
        if recondata:
            if 'currentStmtDate' in recondata:
                del recondata['currentStmtDate']
            if 'prevStmtDate' in recondata:
                del recondata['prevStmtDate']
            # All data lives in MongoDB (recons collection); no Elasticsearch sync
            return True, "Recon Saved Successfully"
        return False, "Failed to save recon"

    def generateDisplayColumns(self, reconId):
        # generating columns for display in UI
        jsonList = []
        filename = '/opt/ngerecon/smartrecon/erecon-flask/%s_columns.json' % reconId.upper()
        recondata = self.find_one({'reconId': reconId})
        if recondata:
            displaycolumns = recondata.get('displayColumns', [])
            for col in displaycolumns:
                col = col.replace('.', '')
                col = col.replace('#', '')
                datatype = 'TEXT'
                jsonList.append({'MDL_FIELD_ID': col, 'UI_DISPLAY_NAME': col, 'WIDTH': 'null', 'MANDATORY': 'M',
                                 'MDL_FIELD_DATA_TYPE': datatype})
            if jsonList:
                with open(filename, 'w') as fout:
                    json.dump(jsonList, fout)
            return True
        return False

    def deleteData(self, condition, query):
        try:
            status, result = self.delete({'reconId': query['reconId']})
            if status:
                # Deleting mongo data (Elasticsearch removed; everything in MongoDB)
                for coll in [SourceReference, MatchRuleReference, MatchRuleSumColumns, Flows]:
                    status, result = coll().delete({'reconId': query['_id']})
                return True, 'Success'
            else:
                return False, 'Failed'
        except Exception as e:
            logr.info(traceback.format_exc())

    def getReconDetails(self, id):
        status, reconDetail = Recons().getAll({})

    def getProcessRecons(self, id, query):
        status, recons = Recons().getAll({"condition": {"reconProcess": query['reconProcess']}})
        allRecons = []
        if status and len(recons['data']) > 0:
            for recon in recons['data']:
                doc = {}
                doc['reconName'] = recon['reconName']
                doc['reconProcess'] = recon['reconProcess']
                if isinstance(recon['sources'], list):
                    doc['sourcesCount'] = len(recon['sources'])
                elif isinstance(recon['sources'], dict):
                    doc['sourcesCount'] = len(recon['sources'].keys())
                doc['sources'] = recon['sources']
                doc['_id'] = recon['_id']
                doc['reconId'] = recon.get('reconId', '')
                allRecons.append(doc)
        return True, allRecons

    def cloneSelectedRecon(self, id, query):
        recon = self.find_one({'reconId': query.get('reconId', '')})
        if recon:
            # saving the current recon data to new cloned recon
            recon['reconId'] = ''
            recon['reconName'] += '_Cloned'
            reconnewsources = []
            reconsources = recon.get('sources', [])
            for reconsource in reconsources:
                reconnewsources.append(reconsource+'_Cloned')
            recon['sources'] = reconnewsources
            del recon['_id']
            self.save(recon)
        else:
            return False, 'Recon data not found for cloning'

        if query.get('cloneSrc', False):
            srcref = SourceReference()
            srcReferences = list(srcref.find({'reconName': query['reconName']}))
            if srcReferences:
                for source in srcReferences:
                    del source['_id']
                    source['source'] += '_Cloned'
                    source['reconName'] += '_Cloned'
                    srcref.save(source)
            else:
                return False, 'Source(s) not found'
        return True, 'Recon cloned successfully'

    def saveRecon(self, id, query):
        srcref = SourceReference()
        try:
            if '_id' in query.keys():
                recon_details = Recons().find_one({'_id': bson.ObjectId(query['_id'])})
                if recon_details:
                    for source in query['sources']:
                        for struct, values in query['sources'][source].items():
                            sourceId = str(uuid.uuid4().int & (1 << 64) - 1) + datetime.datetime.now().strftime(
                                '%d%m%Y%H%M%S')
                            if 'feedId' not in values.keys():
                                values['feedId'] = sourceId
                    Recons().modify(query['_id'], query)

                for source in query['sources']:
                    for struct, values in query['sources'][source].items():
                        reference = srcref.find_one({'feedId': values['feedId']})
                        if reference:
                            reference['reconName'] = query['reconName']
                            reference['source'] = source
                            reference['struct'] = struct
                            srcref.modify(reference['_id'], reference)
                return True, 'Updated successfully'
            else:
                query['isLicensed'] = False
                for source in query['sources']:
                    for struct in query['sources'][source]:
                        sourceId = str(uuid.uuid4().int & (1 << 64) - 1) + datetime.datetime.now().strftime(
                            '%d%m%Y%H%M%S')
                        query['sources'][source][struct]['feedId'] = sourceId
                Recons().save(query)
                return True, 'Added successfully'
        except Exception as e:
            print(traceback.format_exc())
            logr.info(e)
            return False, e

    def getReports(self, id, query):
        if query['stmtDate']:
            stmtDate = datetime.datetime.strptime(query['stmtDate'], '%d/%m/%Y')
        else:
            return False, 'Please Select StatementDate'

        doc = list(ReconExecDetailsLog().find(
            {'reconName': query['reconName'], 'jobStatus': 'Success', 'statementDate': stmtDate}))

        if doc:
            path = hashframe.config.get('mftpath') + os.sep + query['reconName'] + os.sep + datetime.datetime.strftime(
                stmtDate, '%d%m%Y') + '/OUTPUT/'
            filesList = os.listdir(path)
            downloadPathList = []
            for file in filesList:
                fileDict = {'fileName': '', 'downloadPath': ''}
                shutil.copy(path + file, hashframe.config.contentDir)
                key = os.path.basename(path + file).split('.')[0]
                fileDict['fileName'] = key
                fileDict['downloadPath'] = file
                downloadPathList.append(fileDict)
            return True, downloadPathList
        return False, 'No Execution Found For This Date'

    def getFields(self, dummy, query=None):
        """Return dynamic form field definitions. UI expects a list of objects with at least 'key'."""
        if query is None:
            query = {}
        return True, []

    def getDisplayColumns(self, dummy, query):
        resp = {'used': [], 'unused': []}
        # Frontend sends { query: { reconId: reconid } }; support both shapes
        q = query.get('query', query)
        reconId = q.get('reconId', '') or query.get('reconId', '')
        source_id = q.get('source_id', '') or query.get('source_id', '')
        recons = Recons()
        sourcereference = SourceReference()

        # Resolve recon document: configuration page sends recon._id (MongoDB ObjectId),
        # but backend/store use string reconId for lookups; support both.
        recondata = None
        effective_recon_id = reconId
        if reconId and bson.objectid.ObjectId.is_valid(str(reconId)):
            recondata = recons.find_one({'_id': bson.ObjectId(reconId)})
            if recondata:
                effective_recon_id = recondata.get('reconId', '') or reconId
        if recondata is None:
            recondata = recons.find_one({'reconId': reconId})

        if recondata and recondata.get('displayColumns', []):
            resp['used'] = recondata['displayColumns']

        # get all source's (use string reconId for SourceReference collection)
        matchcols = []
        structures = sourcereference.find({"reconId": effective_recon_id})
        cols = []
        for struct in structures:
            matchcols.append(struct.get('source', '') + ' Match')
            fd = struct.get('feedDetails', [])
            for feed in fd:
                if feed.get('required', False):
                    if 'UIDisplayName' in feed:
                        cols.append(feed['UIDisplayName'])
            # Adding Derived columns
            if struct.get('derivedColumns', []):
                cols += struct['derivedColumns']

        # remove duplicate names
        cols = list(dict.fromkeys(cols))
        cols += matchcols

        if resp['used']:
            resp['unused'] = list(set(cols) - set(resp['used']))
        else:
            resp['used'] = cols

        return True, resp


#  Structure Details From MarketPlace Tab For each Structure
class SourceReference(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(SourceReference, self).__init__("sourceReference", hideFields, tasks=tasks)

    def create(self, doc):
        (status, sourceRefDoc) = super(SourceReference, self).create(doc)
        return status, sourceRefDoc

    def get_all(self, query={}, skip=0, limit=10, orderBy=[], fields=None):
        if 'perColConditions' in query:
            query['condition'] = query['perColConditions']
            if 'source' in query['condition']:
                source_val = query['condition']['source']
                if query['condition'].get('sourceType', '') == 'masterdata':
                    query['condition']['master_id'] = source_val
                else:
                    # UI sends source reference _id (ObjectId) as 'source'; ensure _id is ObjectId for match
                    if source_val and bson.objectid.ObjectId.is_valid(str(source_val)):
                        query['condition']['_id'] = bson.ObjectId(source_val)
                    else:
                        query['condition']['_id'] = source_val
                del query['condition']['source']
            # reconId from UI may be ObjectId; SourceReference stores string reconId - use string for match
            if 'reconId' in query.get('condition', {}):
                rid = query['condition']['reconId']
                if rid and bson.objectid.ObjectId.is_valid(str(rid)):
                    recon_doc = Recons().find_one({'_id': bson.ObjectId(rid)})
                    if recon_doc and recon_doc.get('reconId'):
                        query['condition']['reconId'] = recon_doc['reconId']
            del query['perColConditions']
        return super(SourceReference, self).get_all(query, skip, limit, orderBy, fields)

    def downloadSource(self, id, query):
        refernce = self.find_one({'source': query['source'], 'struct': query['struct']})
        if refernce is None:
            df = pandas.DataFrame(refernce['feedDetails'])
        else:
            df = pandas.DataFrame(query['feedDetails'])

        fileName = hashframe.config.uploadDir.get(id, 'file') + os.sep + query['struct'] + 'Reference.csv'
        df = df[['fileColumn', 'dataType', 'datePattern', 'position']]
        if refernce is not None:
            # open a file for writing
            df.to_csv(fileName, index=False)
        else:
            return False, 'No Data Found'
        return True, query['struct'] + 'Reference.csv'

    def loadSourceRef(self, id, query={}):
        if query.get('filter'):
            _file = os.path.join(hashframe.config.get('mftpath'), 'filters', query.get('fileName', ''))
            with open(_file) as f:
                lines = [x for x in f.readlines() if x.strip().replace('\n', '')]
                feed = self.find_one({'reconId': query['reconId'], '_id': bson.ObjectId(query['source_id'])})

                if feed:
                    if 'filters' not in feed.keys():
                        feed['filters'] = lines
                    else:
                        for filter in lines:
                            if filter not in feed['filters']:
                                feed['filters'].append(filter)
                    self.modify(feed['_id'], feed)
                return True, lines
        else:
            ref_file = pandas.read_csv(hashframe.config.uploadDir['file'] + os.sep + query.get('fileName'),
                                       engine='python')
            ref_file.replace('nan', '', inplace=True)
            ref_file.rename(columns=hashframe.config.sourceRefMapper, inplace=True)
            ref_file['position'] = ref_file.index + 1
            ref_file.fillna('', inplace=True)
            return True, ref_file.to_dict(orient="records")

    def getSourceForRecon(self, id, query):
        status, sources = self.getAll({'condition': {'reconName': query['reconName']}})
        reconDetails = []
        if status:
            for source in sources['data']:
                doc = dict()
                doc['reconName'] = source['reconName']
                doc['struct'] = source['struct']
                doc['source'] = source['source']
                doc['referenceSource'] = source['referenceSource']

                if 'position' in source.keys():
                    doc['position'] = source['position']
                else:
                    doc['position'] = sources['data'].index(source) + 1
                reconDetails.append(doc)
            reconDetails = sorted(reconDetails, key=lambda k: k['position'])
        return True, reconDetails

    def storeOrderOfSource(self, id, query):
        if query is not None:
            for i in query:
                self.modify(
                    {'source': i['source'], 'struct': i['struct'], 'reconName': i['reconName']},
                    {'position': i['position']})
        return True, 'Updated SuccessFully'

    def addSourceRef(self, id, query):
        recon_details = Recons().find_one({'_id': bson.ObjectId(query['_id'])})
        for ref in query['sourceRef']:
            reconPath = hashframe.config.get('mftpath') + ref['reconName']
            if not os.path.exists(reconPath):
                os.mkdir(reconPath)
            status, doc = self.get(
                {'reconName': ref['reconName'], 'struct': ref['struct'], 'source': ref['source']})
            if status:
                for source in recon_details['sources']:
                    for struct, values in recon_details['sources'][source].items():
                        if 'feedId' not in doc.keys():
                            if ref['struct'] == struct:
                                doc['feedId'] = values['feedId']
                self.modify(doc['_id'], doc)
            else:
                for source in recon_details['sources']:
                    for struct, values in recon_details['sources'][source].items():
                        if 'feedId' not in ref.keys():
                            if ref['struct'] == struct:
                                ref['feedId'] = values['feedId']
                status, _ = self.create(ref)

        return True, ''

    def getColumns(self, dummy, query):
        source = query.get('source', '')

        # get all source's
        structures = self.find({"source": source})
        cols = []
        for struct in structures:
            fd = struct.get('feedDetails', [])
            for feed in fd:
                if feed['required']:
                    if 'fileColumn' in feed:
                        cols.append(feed['fileColumn'])

        return True, cols

    def updateSourceDetails(self, id, query):
        querydoc = {'_id': bson.ObjectId(query['source_id'])}
        if bson.objectid.ObjectId.is_valid(query['reconId']):
            querydoc['reconId'] = query['reconId']
        sourcefeed = self.find_one(querydoc)
        if sourcefeed:
            try:
                updatedoc = {}
                extname = sourcefeed.get('loadType', '')
                if extname == "":
                    extname = "SWIFT"
                loadername = extname + "Loader"
                loaderObj = eval('prerecon.' + loadername)()

                if not loaderObj:
                    return False, "Unable to find suitable loader to read file"

                # saving enrich columns
                if 'enrichColumnsData' in query:
                    # {'enrichColumnsData': [{'source': 'MoneyBoxPMT', 'enrichColumns': ['TransactionId']}]}
                    updatedoc['enrichColumnsData'] = query['enrichColumnsData']

                    # Adding the columns as derived columns
                    derivedcols = sourcefeed.get('derivedColumns', [])
                    for ec in query['enrichColumnsData']:
                        derivedcols += ec.get('enrichColumns', [])

                    updatedoc['derivedColumns'] = derivedcols
                    self.modify(sourcefeed['_id'], updatedoc)
                    return True, 'Enrich columns updated'

                mftPath = os.path.join(hashframe.config.get('mftpath'))
                filepath = os.path.join(mftPath, "sources", sourcefeed.get('sourceId', ''), sourcefeed['fileName'])

                extractfilter = []
                extractdata = sourcefeed.get('filterMergeData', [])
                if 'filterMergeData' in query:
                    extractdata = query['filterMergeData']
                    updatedoc['filterMergeData'] = extractdata

                for row in extractdata:
                    fd = row['filterData']
                    for column in fd:
                        if 'filter' in column or 'condition' in column:
                            extractfilter.append(column)

                # checking if the start of data is set
                startdata = sourcefeed.get('startdata', '')
                if 'startdata' in query:
                    startdata = query['startdata']
                    updatedoc['startdata'] = query['startdata']

                # checking if the end of data is set
                enddata = sourcefeed.get('endata', '')
                if 'enddata' in query:
                    enddata = query['enddata']
                    updatedoc['enddata'] = query['enddata']

                fileMergeData = sourcefeed.get('fileMergeData', [])
                if 'fileMergeData' in query:
                    filenameextractdata = query['fileMergeData']
                    updatedoc['fileMergeData'] = filenameextractdata

                filenamefilter = []
                for fmd in fileMergeData:
                    fd = fmd['filterData']
                    for column in fd:
                        filenamefilter.append(column)

                feed_def = pandas.DataFrame(sourcefeed['feedDetails']).fillna('')
                # required_fields = feed_def[feed_def['required'].replace('', False)]
                required_fields = feed_def
                required_fields['position'] = required_fields['position'].astype(np.int64) - 1
                params = {'headerColumns': query.get('headerColumns', []), 'feedformat': required_fields,
                          'dataextract': extractfilter, 'filenamedataextract': filenamefilter,
                          'startdata': startdata, 'enddata': enddata}
                loadedData = loaderObj.loadFile([filepath], params)
                if type(loadedData) == tuple:
                    loadedData = loadedData[1]
                if loadedData.empty:
                    return False, "Failed to update"

                # removing feed file name column if present
                if 'FEED_FILE_NAME' in loadedData.columns:
                    del loadedData['FEED_FILE_NAME']

                # getting the column types of loaded data
                columns = self.getColumnType(loadedData)

                # if merge data is present adding the required columns into source feed
                if 'masterMergeData' in query:
                    mastermergedata = query['masterMergeData']

                    for mmd in mastermergedata:
                        # getting master source data
                        masterdata = self.find_one({'sourceType': 'masterdata', 'master_id': mmd['source']})
                        if not masterdata:
                            return False, "Unable to get master data"
                        master_feed_details = masterdata.get('feedDetails', [])
                        masterfieldcolumns = mmd.get('join')
                        feedposition = len(columns)
                        for mfd in master_feed_details:
                            if mfd['fileColumn'] in masterfieldcolumns:
                                feedposition += 1
                                mfd['position'] = feedposition
                                mfd['source'] = "masterData"
                                columns.append(mfd)

                    updatedoc['masterMergeData'] = mastermergedata

                # updating into source feed details
                if 'headerColumns' in query:
                    updatedoc['headerColumns'] = query['headerColumns']
                updatedoc['feedDetails'] = columns
                if '_rowIndex' in query:
                    updatedoc['skiprows'] = int(query['_rowIndex']) + 1

                self.modify(sourcefeed['_id'], updatedoc)

                return True, "Source updated"
            except Exception as e:
                print("EXCEPTION:%s" % e)
                print(traceback.print_exc())
                return False, "Unable to update source feed definition"
        return False, 'Unable to find source'

    def saveSourceDetails(self, id, query, checkFileProperty=True, deriveColumn=False):
        try:
            columns = []

            if not query.get('sourceId') and query.get('_id'):
                query['sourceId'] = query['_id']

            reconId = query.get('reconId', '')
            if not reconId:
                return False, "Invalid recon Id"
            # UI sends recon._id (ObjectId); SourceReference must store string reconId from Recons doc
            if bson.objectid.ObjectId.is_valid(str(reconId)):
                recon_doc = Recons().find_one({'_id': bson.ObjectId(reconId)})
                if recon_doc and recon_doc.get('reconId'):
                    reconId = recon_doc['reconId']
            query['reconId'] = reconId
            sourceId = query.get('sourceId', '')
            if not sourceId:
                return False, "Invalid source selected"
            source_data = SourceData().find_one({"_id": bson.ObjectId(sourceId)})
            if not source_data:
                return False, "Invalid source data selected"
            query['source'] = source_data.get('name', '')
            feedCount = list(self.find({'reconId': query['reconId']}))
            if source_data['type']=='database':
                data= {'delimiter':','}
                data['sourceId'] = sourceId
                data['reconId'] = reconId
                data['source'] = query.get('source', '')
                data['struct'] = query.get('source', '') + '_' + str(len(feedCount) + 1)
                data['position'] = len(feedCount) + 1
                data['filters'] = []
                data['derivedColumns'] = []
                conn = MysqlConnection()
                (status,result) = conn.connect("dummy",source_data)
                loadedData = pandas.DataFrame(result)
            else:
                mftPath = os.path.join(hashframe.config.get('mftpath'))
                finalfilename = os.path.join(mftPath, "sources", sourceId, source_data['fileName'])

                delimiter = ','
                if checkFileProperty:
                    status, doc = self.getSourceProperties(finalfilename)
                    if status and doc:
                        delimiter = doc['delimiter']
                        data = {'delimiter': doc['delimiter'],
                                'loadType': doc['loadType'], 'skiprows': query.get('skipRows', 0),
                                'skipfooter': query.get('skipFooter', 0),
                                'filePattern': doc['filePattern'], 'fileExtension': doc['fileExtension']}
                        data['filters'] = []
                        data['derivedColumns'] = []
                        data['source'] = query.get('source', '')
                        data['struct'] = query.get('source', '') + '_' + str(len(feedCount) + 1)
                        data['fileName'] = source_data['fileName']
                        data['position'] = len(feedCount) + 1
                        data['sourceId'] = sourceId
                        data['reconId'] = reconId
                    else:
                        return False, "Unable to get source properties"
                else:
                    # Properties of file will be in Query
                    data = copy.deepcopy(query)

                # # Read Sample File of Source
                # Determining the file type by file extention and loading

                loaderObj = None
                loadername = ''
                fileloadmap = hashframe.config.get('fileproperties')
                fn, fileextention = os.path.splitext(source_data['fileName'])
                fileextention = fileextention.strip('.')
                for extname, extdata in fileloadmap.items():
                    extfiletypes = extdata.get('types', [])
                    if fileextention in extfiletypes:
                        loadername = extname + "Loader"
                        loaderObj = eval('prerecon.' + loadername)()
                        break

                if not loaderObj:
                    return False, "Unable to find loader to load data"

                if 'swift' in loadername.lower():
                    finalfilename = [finalfilename]
                if loadername == 'PDFLoader':
                    tables = tabula.read_pdf(finalfilename,pages=1,multiple_tables=True)
                    status = True
                    loadedData = pandas.DataFrame(tables[0])
                else:
                    status, loadedData = loaderObj.loadFile(finalfilename, params={'loadtype': 'initial',
                                                                            'delimiter': delimiter,
                                                                            'skiprows': int(query.get('skiprows', 0)),
                                                                            'skipfooter': int(query.get('skipfooter', 0))})
                if not status:
                    return False, loadedData

            for col in loadedData.columns:
                columns.append({'fileColumn': col, 'dataType': 'str', 'required': False, 'datePattern': '',
                                'position': loadedData.columns.get_loc(col) + 1, 'UIDisplayName':col})
            columns = self.getColumnType(loadedData)

            if query.get('feedDetails'):
                data['feedDetails'] = query['feedDetails']
            else:
                data['feedDetails'] = columns

            # Condition to save Source Details or not
            data['filters'] = query.get('filters', [])
            data['derivedColumns'] = query.get('derivedColumns', [])
            data['saveSourceDetails'] = query.get('saveSourceDetails', True)
            data['secondStructure'] = query.get('secondStructure', False)

            # Call Function to save Feed Details
            status, srcrefid = self.saveFeedDetails(data, deriveColumn)
            data['_id'] = str(srcrefid)

            # Delete _id in data to return
            #if '_id' in data:
            #    del data['_id']
            loadedData = loadedData.fillna('0')
            loadedData = loadedData[0:500]
            data['data'] = loadedData.to_dict(orient='records')
            data['data'] = json.dumps(data['data'], default=self.myConverter)

            return True, data
        except Exception as e:
            print("Exception:%s" % e)
            print(traceback.print_exc())
            return False, 'Error in saving source details'

    def myConverter(self, data):
        if isinstance(data, datetime.datetime):
            return data.__str__()

    def skipRows(self, id, query):
        feed = self.find_one({'reconName': query['reconName'], 'source': query['source']})
        feed['skiprows'] = feed.get('skiprows', 0) + query['skiprows']
        feed['skipfooter'] = feed.get('skipfooter', 0) + query.get('skipfooter', 0)
        self.modify(feed['_id'], feed)
        status, data = self.saveSourceDetails('dummy', feed, checkFileProperty=False)
        return True, data

    def saveFeedDetails(self, query, derivedColumn=False):
        # Copy of sourceDetails
        feedBackUp = query.copy()

        # Find existing Feed For source
        feed = self.find_one({'sourceId': feedBackUp.get('sourceId', ''), 'reconId': feedBackUp.get('reconId', '')})
        if feed:
            feed_id = str(feed['_id'])
            # Function called From derivedColumns Function
            if derivedColumn:
                feedBackUp['feedDetails'] = feed['feedDetails']
                feedBackUp['filters'] = query['filters']
                feed['filters'] = query['filters']
                feedBackUp['derivedColumns'] = query['derivedColumns']
                feed['derivedColumns'] = query['derivedColumns']

            # Function will be called from loadSampleFile or while Uploading sampleFile
            if query['saveSourceDetails'] is False:
                if 'saveSourceDetails' in feed.keys():
                    del feedBackUp['saveSourceDetails']
                if 'fileName' in query:
                    feed['fileName'] = query['fileName']
                    status, doc = self.modify(feed['_id'], feed)
                return True, feed_id

            if 'saveSourceDetails' in feedBackUp.keys():
                del feedBackUp['saveSourceDetails']

            # Modify the existing FeedDef with updated Details
            status, doc = self.modify(feed['_id'], feedBackUp)
            return True, feed_id
        # If no Feed found for source saveDetails directly to mongo
        else:
            # not to store saveSourceDetails varibale in sourceEntry
            if 'saveSourceDetails' in feedBackUp.keys():
                del feedBackUp['saveSourceDetails']

            # saving feed data
            srcref_id = self.save(feedBackUp)
            return True, srcref_id

    def getColumnType(self, df):
        columns = []
        for col in df.columns:
            coldatatype = 'str'
            # coltype = ReconDetails().infer_dtypes(df[col])
            # if coltype == 0.0:
            #     coldatatype = 'np.float64'
            columns.append({'fileColumn': col, 'dataType': coldatatype, 'required': False, 'datePattern': '',
                'position': df.columns.get_loc(col) + 1,'UIDisplayName':col})
        return columns

    def loadSampleFile(self, id, query):
        source_id = query.get('sourceId', '')
        if isinstance(source_id, dict):
            source_id = source_id['$oid']
        doc = SourceData().find_one({'_id': bson.ObjectId(source_id)})
        if not doc:
            return False, "Unable to load source"
        doc['saveSourceDetails'] = False

        if doc:
            status, data = self.saveSourceDetails('dummy', doc, checkFileProperty=False)

            if not status:
                doc['fileLoaded'] = False
                doc['msg'] = data
                return True, doc
            data['feedDetails'] = doc
            # data['feedDetails'] = doc['feedDetails']
            query['showOriginal'] = True

            if query.get('showOriginal', False):
                columns = []
                jdata = json.loads(data['data'])
                for col in jdata[0]:
                    columns.append({'fileColumn': col, 'dataType': 'str', 'required': False, 'datePattern': '',
                                    'position': 1, 'UIDisplayName': col})
                data['feedDetails'] = columns

            data['fileLoaded'] = True
            data['sourceReferenceId'] = doc['_id']
            return status, data
        else:
            doc['msg'] = 'Please Upload Sample File'
            doc['fileLoaded'] = False
            return True, doc

    def saveFilters(self, id, query):
        sourceRefrences = list(self.find({'reconId': query['reconId'], '_id': bson.ObjectId(query['source_id'])}))
        for i in sourceRefrences:
            for filter in query['filters']:
                if filter not in i['filters']:
                    i['filters'].append(filter)
            self.modify(i['_id'], i)
        return True, ''

    def deleteSource(self, id, query):
        status, data = self.delete(query)
        if status:
            for coll in [MatchRuleReference]:
                status, result = coll().delete({'reconName': query['reconName'], 'reconProcess': query['reconProcess']})
                return True, 'Source Successfully Deleted'
        else:
            return False, 'Failed'

    def checkFilePropertyExpression(self, doc, data):
        with open('/usr/share/nginx/www/ngerecon/flask/JSON/expression.json', "r") as f:
            expressions = json.load(f)
        reqExpe = expressions[doc['type']][doc['filter_type']]
        reqExpe = reqExpe.replace('$colName', doc['columnName'])
        reqExpe = reqExpe.replace('$colValue', doc['value'])
        exp = "df['" + doc['columnName'].replace(' ', '') + "Derived'] = " + reqExpe
        if 'index' in doc and doc['index'] is not None:
            exp = exp.replace('$index', str(doc['index']))
        else:
            exp = exp.replace('$index', '')

        feed = self.find_one({'reconName': data['reconName'], 'source': data['source']})
        data['filters'].append(exp)
        data['derivedColumns'].append(doc['columnName'].replace(' ', '') + "Derived")
        if feed:
            status, sourceData = self.saveSourceDetails('dummy', feed, checkFileProperty=True)
        df = pandas.DataFrame(sourceData['data'])
        if df is not None:
            for exp in data['filters']:
                logr.infoexp
                exec (exp)
        doc = {}
        doc['filters'] = data['filters']
        doc['derivedColumns'] = data['derivedColumns']
        doc['data'] = df
        return True, doc

    def getDelimiter(self, sourcefile, delimiterlist):
        try:
            file = open(sourcefile, 'r')
            data = " ".join(file.readlines()[0:25])
            countlist = []

            for delimiter in delimiterlist:
                countlist.append(data.count(str(delimiter)))

            max_value = max(countlist)
            max_index = countlist.index(max_value)
            logr.info("Delimiter in file is %s" % (delimiterlist[max_index]))

            return delimiterlist[max_index]
        except Exception as e:
            logr.info("Below Error Occured while Geting Delimiter")
            logr.info(e)

    def getSourceProperties(self, sourcefile):
        fileName = os.path.basename(sourcefile)
        fileExtension = fileName.split('.')

        if len(fileExtension) > 2:
            for ext in fileExtension:
                if ext in hashframe.config.get('extensionCheck'):
                    fileExtension = ext
                    break
        else:
            fileExtension = fileName.split('.')[1]

        filePattern = self.getfilePattern(fileName.split('.')[0]) + '.' + fileExtension
        loadType, delimiter = self.fileTypeMapper(sourcefile, fileExtension)
        if fileExtension == 'swf':
            loadType = 'SWIFT'
        if fileExtension == 'mNSL':
            loadType = 'FixedFormat'

        doc = dict()
        doc['loadType'] = loadType
        doc['delimiter'] = delimiter
        doc['filePattern'] = filePattern
        doc['fileExtension'] = fileExtension

        return True, doc

    def fileTypeMapper(self, sourcefile, fileExtension):
        delimiter = None
        delimiterList = self.getDelimiterList()

        fileExtension = fileExtension.lower()
        if fileExtension not in hashframe.config.get('checkforDelimiter')['listOfNonDelimitedTypes']:
            delimiter = self.getDelimiter(sourcefile, delimiterList)

        if fileExtension in hashframe.config.get('checkforDelimiter')['listOfNonDelimitedTypes'] and fileExtension == 'mcrb' and fileExtension == 'mNSL':
            delimiter = 'NA'
            loadType = 'FixedFormat'
        if fileExtension != 'mcrb':
            loadType = self.getLoadType(fileExtension, delimiter)

        return loadType, delimiter

    def getfilePattern(self, filename):
        ext = "".join(['d' if x.isdigit() else x for x in filename])
        ext = filename[0:5] + '*.*'
        prev = ext[0]
        count = 1
        for c in ext[1:]:
            if prev != c:
                if prev == 'd':
                    ext = ext.replace(prev * count, '[0-9]{' + str(count) + '}', 1)
                    count = 1
                else:
                    count = 1
            else:
                count += 1
            prev = c
        else:
            if prev == 'd':
                ext = ext.replace(prev * count, '[0-9]{' + str(count) + '}', 1)
        return ext

    def getDelimiterList(self):
        delimiterList = []
        for key, property in hashframe.config.get('fileproperties').items():
            if 'delimiter' in property.keys():
                delimiterList.extend(property['delimiter'])
        return delimiterList

    def getLoadType(self, fileExtension, delimiter):
        loadType = ''
        fileExtension = fileExtension.lower()
        if delimiter is None:
            for key, property in hashframe.config.get('fileproperties').items():
                if fileExtension in property['types']:
                    loadType = key
        else:
            for key, property in hashframe.config.get('fileproperties').items():
                if fileExtension in property['types'] and delimiter in property.get('delimiter', ''):
                    loadType = key
        return loadType

    def generateFilter(self, column, fullVal, partVal, regX, frontChar, rearChar, filterModule, filterColumn,
                       filters=[]):
        regexVal = frontChar + partVal + rearChar
        nopartVal = False
        if not filters:
            string = "df['" + column + "_Derived'" + ']='

        for fil in filters:
            if column in fil.split('=')[0]:
                string = 'df.loc[df["' + column + '_Derived"]=="",' + '"' + column + '_Derived"]='
            else:
                string = 'df["' + column + '_Derived"' + ']='
        groups = re.search(regX, fullVal).groups() if re.search(regX, fullVal) else []

        if regexVal not in groups:
            nopartVal = True
            regX = regX.replace(frontChar, '').replace(rearChar, '').replace('\\', '')
            groups = re.findall(regX, fullVal) if re.findall(regX, fullVal) else []

        for index, group in enumerate(groups):
            if partVal in group:
                idx = str(index)
                break
        if not nopartVal:
            exp = 'df["' + column + '"].apply(lambda x:' + 're.search("' + regX + '",str(x)).groups()[' + str(
                idx) + '].replace("' + frontChar + '","").replace("' + rearChar + '","") if re.search("' + regX + '",str(x)) else "" )'
        else:
            exp = 'df["' + column + '"].apply(lambda x:' + 're.findall("' + regX + '",str(x))[' + str(
                idx) + '].replace("' + frontChar + '","").replace("' + rearChar + '","") if re.findall("' + regX + '",str(x)) else "" )'

        if len(filterModule) > 0:
            string = "df.loc[" + filterModule + ',"' + filterColumn + '"]=' + exp

        else:
            string += exp

        return True, string

    def deriveConditionColumns(self, id, data):
        reconName = data.get('reconName', '')
        reconProcess = data.get('reconProcess', '')
        source = data.get('source', '')
        customDerivedColumns = data.get('customDerivedColumns', [])

        srcRef = SourceReference()
        srcstruct = srcRef.find_one({'source': source, 'reconName': reconName})
        if srcstruct:
            filters = srcstruct.get('filters', [])
            derivedColumns = srcstruct.get('derivedColumns', [])

            for dc in customDerivedColumns:
                newDerivedColumnName = dc.get('newCustomColumn', '')
                customFilterList = dc.get('customFilterList', [])

                if newDerivedColumnName not in derivedColumns:
                    derivedColumns.append(newDerivedColumnName)

                filterexp = "df['%s'] = " % newDerivedColumnName
                for dc in customFilterList:
                    if 'selectedField' in dc:
                        sfbox = dc.get('textSFBox', False)
                        if sfbox:
                            filterexp += int(dc['selectedField'])
                        else:
                            filterexp += "df['%s'] " % dc['selectedField']

                    filterexp += dc['operation']

                    if 'selectedLastField' in dc:
                        slfbox = dc.get('textSLFBox', False)
                        if slfbox:
                            filterexp += dc['selectedLastField']
                        else:
                            filterexp += " df['%s'] " % dc['selectedLastField']
                filterexp = filterexp.strip()
                if filterexp not in filters:
                    filters.append(filterexp)
            srcRef.modify(srcstruct['_id'], {'derivedColumns': derivedColumns, 'filters': filters,
                                             'customDerivedColumns': customDerivedColumns})

        return True, "Unable to derive a new column"

    def deriveColumns(self, id, query):
        try:
            partVal = str(query['selectedText'])
            fullVal = str(query['completeValue'])
            column = str(query['selectedColumn'])
            filterModule = query.get('filterModule', '')
            filterColumn = query.get('filterColumn', '')

            expression = self.checkforSubstring(partVal, fullVal, column, filterModule, filterColumn)
            structure = self.find_one({'reconId': query['reconId'], '_id': bson.ObjectId(query['source_id'])})
            if expression:
                expression = expression.replace(column + '_Derived', query['columnName'])
                if len(query['filters']) > 0:
                    try:
                        query['filters'].index(expression)
                        index = 0
                    except:
                        index = -1
                    if index == -1:
                        query['filters'].append(expression)
                else:
                    query['filters'].append(expression)
            else:
                ext = "".join(['w' if x.isalpha() else '' 'd' if x.isdigit() else x for x in partVal])

                specialChar = ['/', ':', '-', '~', '_', '%']
                charList = [char for char in specialChar if char in partVal]

                wcount = ext.count('w')
                lcount = ext.count('d')
                scount = len("".join([x for x in ext if x not in ['w', 'd']]))

                if lcount > 0 and wcount > 0:
                    regX = '([A-Za-z0-9' + ''.join(charList) + ']+)'
                elif lcount + scount == len(partVal) or wcount + scount == len(partVal):
                    if lcount > 0:
                        regX = '([0-9' + ''.join(charList) + ']+)'
                    else:
                        regX = '([A-Za-z ' + ''.join(charList) + ']+)'

                frontVal, rearVal, frontChar, rearChar = self.checkforSurrounding(fullVal, partVal, regX)
                if frontVal:
                    regX = regX.replace('(', frontVal)
                if rearVal:
                    regX = regX.replace(')', rearVal)

                if '/' in regX:
                    regX = regX.replace('/', '\/')

                status, expression = self.generateFilter(column, fullVal, partVal, regX, frontChar, rearChar,
                                                         filterModule,
                                                         filterColumn)
                expression = expression.replace(column + '_Derived', query['columnName'])

                if len(query['filters']) > 0:
                    try:
                        query['filters'].index(expression)
                        index = 0
                    except:
                        index = -1
                    if index == -1:
                        query['filters'].append(expression)
                else:
                    query['filters'].append(expression)

            query['derivedColumns'].append(query['columnName'])

            structure['saveSourceDetails'] = False
            structure['filters'] = query['filters']
            if 'derivedColumns' in structure.keys():
                structure['derivedColumns'].extend(query['derivedColumns'])
            else:
                structure['derivedColumns'] = query['derivedColumns']
            if structure:
                status, sourceData = self.saveSourceDetails('dummy', structure, checkFileProperty=False,
                                                            deriveColumn=True)
            df = pandas.DataFrame(eval(sourceData['data']))
            df = df.fillna('')
            if df is not None:
                exec (expression)

            columns = self.getColumnType(df)
            query['saveSourceDetails'] = True

            query['feedDetails'] = columns
            query['data'] = df
            if '_id' in query:
                del query['_id']
            query['data'] = query['data'].to_dict(orient='records')
            query['data'] = json.dumps(query['data'], default=self.myConverter)

            return True, query
        except Exception as e:
            print(traceback.format_exc())
            return False, 'Internal Error'

    def checkforSubstring(self, partVal, fullVal, column, filterModule, filterColumn):
        expression = None
        if fullVal == partVal:
            expression = "df['" + column + "_Derived']=df['" + column + "']"
            return expression
        fullVal = fullVal.replace(partVal, '$' * len(partVal))
        derived = fullVal.replace(' ', '')
        occursatFirstPosition = False
        occursatLastPosition = False
        if filterModule and filterColumn:
            initialPart = "df.loc[" + filterModule + ",'" + column + "_Derived']"
        else:
            initialPart = "df['" + column + "_Derived']"

        if derived.find('$') == 0:
            occursatFirstPosition = True
            if derived[derived.find('$') + len(partVal)].isalnum():
                expression = initialPart + " = df['" + column + "'].fillna('').astype(str).str[" + str(
                    fullVal.find('$')) + ":" + str(fullVal.find('$') + len(partVal)) + "]"

        if derived.find('$') + len(partVal) == len(derived):
            occursatLastPosition = True
            if derived[len(derived) - len(partVal) - 1].isalnum():
                expression = initialPart + " = df['" + column + "'].fillna('').astype(str).str[" + str(
                    fullVal.find('$')) + ":" + str(fullVal.find('$') + len(partVal)) + "]"

        if not occursatFirstPosition:
            if derived[derived.find('$') - 1].isalnum():
                expression = initialPart + " = df['" + column + "'].fillna('').astype(str).str[" + str(
                    fullVal.find('$')) + ":" + str(fullVal.find('$') + len(partVal)) + "]"

        if not occursatLastPosition:
            if derived[derived.find('$') + len(partVal)].isalnum():
                expression = initialPart + " = df['" + column + "'].fillna('').astype(str).str[" + str(
                    fullVal.find('$')) + ":" + str(fullVal.find('$') + len(partVal)) + "]"

        return expression

    def checkforSurrounding(self, fullVal, partVal, regX):
        substring1 = fullVal[:fullVal.find(partVal)]
        substring2 = fullVal[fullVal.find(partVal) + len(partVal):]
        index1, index2 = self.getNearestSplIdx(fullVal, partVal, substring1, substring2)
        frontVal = None
        rearVal = None
        frontChar = ''
        rearChar = ''

        if index1 is not None:
            frontspaces = fullVal[index1 + 1:fullVal.find(partVal)]
            frontVal = '(' + substring1[index1] + frontspaces
            frontChar = substring1[index1]

        if index2 is not None:
            backspaces = fullVal[fullVal.find(partVal) + len(partVal):fullVal.find(partVal) + len(partVal) + index2]
            rearVal = backspaces + substring2[index2] + ')'
            rearChar = substring2[index2]
        return frontVal, rearVal, frontChar, rearChar

    def getNearestSplIdx(self, fullVal, partVal, substring1, substring2):
        specialChar = {'/', ':', '-', '~', '_', '%'}
        indexList1 = []
        indexList2 = []
        for char in specialChar:
            if char in substring1:
                indexList1.append(max(self.findOccurrences(substring1, char)))
            if char in substring2:
                indexList2.append(min(self.findOccurrences(substring2, char)))

        # logr.infoindexList1, indexList2

        if indexList1 and indexList2:
            return max(indexList1), min(indexList2)

        elif indexList1 or indexList2:
            if indexList1:
                return max(indexList1), None
            else:
                return None, min(indexList2)
        else:
            return None, None

    def findOccurrences(self, s, ch):
        return [i for i, letter in enumerate(s) if letter == ch]


#  Recon Meta Info
class ReconMetaInfo(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ReconMetaInfo, self).__init__("reconMetaInfo", hideFields)

    def create(self, doc):
        (status, reconMeta) = super(ReconMetaInfo, self).create(doc)
        return status, reconMeta


# FixedStructure
class FixedStructure(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(FixedStructure, self).__init__("fixedStructure", hideFields)
        self.positions = []
        self.names = []
        self.typedic = {}

    def create(self, doc):
        (status, fixedstruct) = super(FixedStructure, self).create(doc)
        return status, fixedstruct

    def getDatePatterns(self, data):
        doc = list(self.find({'filePattern': data}))
        return doc[0]['feedDetails']

    def buildColPostionsandNames(self, data):
        try:
            reqDoc = self.find_one({'filePattern': data['filePattern']})
            typesdic = {}
            for eachDict in reqDoc['feedDetails']:
                self.positions.append((int(eachDict['From']), int(eachDict['To'])))
                self.names.append(eachDict['fileColumn'])
                typesdic[str(eachDict['fileColumn'])] = str(eachDict['DataType'])
                pos = self.positions
                colnames = self.names

            return pos, colnames, typesdic
        except Exception as e:
            print(e)


# Recon Processes information collection
class ReconProcess(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(ReconProcess, self).__init__("reconProcessDetails", hideFields, tasks=tasks)

    def create(self, doc):
        (status, reconProcessDetails) = super(ReconProcess, self).create(doc)
        return status, reconProcessDetails

    def saveProcessDetail(self, id, query):
        doc = ReconProcess().find_one({'reconProcess': query['reconProcess']})
        if doc:
            doc['reconProcess'] = query['reconProcess']
            if 'imagePath' in query.keys():
                doc['imagePath'] = query['imagePath']
            if 'isLicensed' in query.keys():
                doc['isLicensed'] = query['isLicensed']
            status, data = ReconProcess().modify(doc['_id'], doc)
            return True, 'Process updated successfully'
        query['isLicensed'] = False
        doc = self.save(query)
        return True, 'Uploaded'

    def getJobProcess(self, id, query):
        status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        if doc:
            doc['statementDate'] = doc['statementDate'].strftime("%d%m%Y")
        return True, doc


# reorder Column Collection
class ColumnConfiguration(hashframe.MongoCollection):
    def __init__(self):
        super(ColumnConfiguration, self).__init__('columnConfiguration')

    def create(self, doc):
        (status, columnConfiguration) = super(ColumnConfiguration, self).create(doc)
        return status, columnConfiguration


# recon Summary Collection
class ReconSummary(hashframe.MongoCollection):
    def __init__(self):
        super(ReconSummary, self).__init__('recon_summary')

    def create(self, doc):
        (status, reconSummary) = super(ReconSummary, self).create(doc)
        return status, reconSummary

    def getSummary(self, query):
        doc = self.find_one(query)
        return True, doc


class WizardReconSummary(hashframe.MongoCollection):
    def __init__(self):
        super(WizardReconSummary, self).__init__('wizard_recon_summary')


# Recon Details Collections
class ReconDetails(hashframe.MongoCollection):
    def __init__(self):
        super(ReconDetails, self).__init__("recon_details")

    def create(self, doc):
        (status, recon_details) = super(ReconDetails, self).create(doc)
        return status, recon_details

    def getDashboardSummary(self, id):
        status, doc = UserManagement().ReconAssignment().getReconDetails()
        if status:
            total = len(doc)
            ExecLog = []
            data = {'reconsExceuted': 0, 'successCount': 0, 'failureCount': 0}
            for recon in doc:
                if recon['reconProcess'] not in data.keys():
                    # data[recon['reconProcess']] = []
                    data['executedReconsList'] = []
                    data[recon['reconProcess']] = []
                data[recon['reconProcess']].append(recon['reconName'])
                execlog = list(ReconExecDetailsLog().getMaxReconExecutionDoc([recon['reconName']]))

                # execlog = ReconExecDetailsLog().find_one(
                #     {"reconName": recon['reconName']},
                #     sort=[('RECON_EXECUTION_ID', -1)])
                if execlog:
                    execlog = execlog[0]
                    data['reconsExceuted'] += 1
                    data['executedReconsList'].append(recon['reconName'])
                    if execlog['jobStatus'] == 'Success':
                        data['successCount'] += 1
                    else:
                        data['failureCount'] += 1
                det = list(ReconExecDetailsLog().getMaxReconExecutionDoc([recon['reconName']]))

                if det is not None and len(det) > 0:
                    det = det[0]
                    det['reconProcess'] = recon['reconProcess']
                    ExecLog.append(det)
            if len(ExecLog):
                data['msg'] = 'reconExecution details'
                data['total'] = len(ExecLog)
                for i in ExecLog:
                    i['statementDate'] = datetime.datetime.strftime(i['statementDate'], '%Y-%m-%d')
            # else:
            #     return True, "There is no execution details"
            data['totalAssignedRecons'] = total
            data['reconDeatails'] = doc
            data['reconExecutionDetailsLog'] = ExecLog
            return True, data
        else:
            return False, 'No Recons assigned for user'

    def exportAllCsv(self, id, query):
        data = {}
        status, log = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        log['statementDate'] = log['statementDate'].strftime("%d%m%Y")
        if log:
            filePath = hashframe.config.contentDir + flask.session["sessionData"]["userId"]
            if not os.path.exists(filePath):
                os.mkdir(filePath)
            fileName = filePath + '/' + query['reportPath']
            reportPath = hashframe.config.get('mftpath') + query['reconName'] + '/' + log[
                'statementDate'] + '/' + 'OUTPUT' + '/' + query['reportPath']
            copyfile(reportPath, fileName)
            fileName = flask.session["sessionData"]["userId"] + '/' + query['reportPath']
            return True, fileName
        return False, 'No Execution Details Available'

    def getOlfFormatReport(self, id, query):
        status, log = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        log['statementDate'] = log['statementDate'].strftime("%d%m%Y")
        if log:
            filePath = hashframe.config.contentDir + flask.session["sessionData"]["userId"]
            if not os.path.exists(filePath):
                os.mkdir(filePath)
            path = hashframe.config.get('mftpath') + query['reconName'] + '/' + log[
                'statementDate'] + '/' + 'OUTPUT' + '/'
            outfiles = os.listdir(path)
            columnList = []
            alldf = pandas.DataFrame()
            recon = Recons().find({'reconName': query['reconName']})
            if status:
                for source in recon['sources'].keys():
                    if query['type'] == 'Matched':
                        files = [source + '.csv', source + '_Self_Matched.csv']
                    elif query['type'] == 'UnMatched':
                        files = [source + '_UnMatched.csv']

                    for file in files:
                        if file in os.listdir(path):
                            status, converters = ReconDetails().getConverters(query['reconName'], source)
                            # converters['System_Idx'] = str
                            logr.info(path + file)
                            df = pandas.read_csv(path + file)
                            for key, val in converters.items():
                                df[key] = df[key].astype(val)
                            if df.empty:
                                continue
                            status, doc = ColumnConfiguration().get({"reconName": query['reconName'], "source": source})
                            if status:
                                columnList.extend(doc['columns'])
                                seen = set()
                                columnList = [x for x in columnList if not (x in seen or seen.add(x))]

                            # matchfil = ['(df["%s"].fillna("") == "MATCHED")' % col for col in df.columns if
                            #             "Match" in col and 'Self Matched' not in col]
                            # matchfil = "&".join(matchfil)
                            # if 'Self Matched' in df.columns:
                            #     matchfil = matchfil + '|(df["Self Matched"].fillna("")=="MATCHED")'
                            # matchfil = eval(matchfil)

                            if len(df) > 0:
                                # logr.info(len(df))
                                if query['type'] == 'Matched':
                                    df['MATCHING_STATUS'] = 'MATCHED'
                                elif query['type'] == 'UnMatched':
                                    df['MATCHING_STATUS'] = 'UNMATCHED'

                                # df.loc[matchfil, 'MATCHING_STATUS'] = 'MATCHED'
                                # df.loc[df['MATCHING_STATUS'].fillna('') == '', 'MATCHING_STATUS'] = 'UNMATCHED'
                                # df=df[keyColumns+['MATCHED']]
                                # if alldf.empty:
                                #     alldf = pandas.concat([df, alldf], join_axes=[df.columns])
                                # else:
                                #     alldf = pandas.concat([df, alldf], join_axes=[alldf.columns])
                                alldf = alldf.append(df)
                                logr.info(alldf.head())
                                if len(columnList) > 0:
                                    alldf = alldf[columnList + ['MATCHING_STATUS']]
                                alldf = alldf.reset_index(drop=True)
                # logr.info(alldf['MATCHING_STATUS'].unique())
                # if query['type']=='Matched':
                #     alldf=alldf[alldf['MATCHING_STATUS']=='MATCHED']
                # else:
                #     alldf=alldf[alldf['MATCHING_STATUS']=='UNMATCHED']

            for col in alldf.columns.tolist():
                alldf[col] = alldf[col].fillna(ReconDetails().infer_dtypes(alldf[col]))

            alldf = alldf.replace('nan', '')
            alldf.rename(columns={'SOURCE': "SOURCE_NAME"}, inplace=True)

            # if query['reconName'] in hashframe.config.reconMapper.keys():
            #     infoJson=hashframe.config.reconMapper[query['reconName']]
            #     if 'expressions' in infoJson:
            #         for exp in infoJson['expressions']:
            #             exec(exp)
            #
            #     if 'sortOn' in infoJson:
            #         alldf=alldf.sort_values(by=infoJson['sortOn'])
            #     if 'apostrophe' in infoJson:
            #         for col in infoJson['apostrophe']:
            #             alldf[col]="'"+alldf[col].astype(str)

            fileName = query['reconName'] + '_' + query['type'] + '_' + str(
                datetime.datetime.now()) + '.csv'
            alldf.to_csv(filePath + os.sep + fileName, index=False)
            return True, flask.session["sessionData"]["userId"] + '/' + fileName
        else:
            return False, 'No Execution Details Available'

    def getReportDetails(self, id, query):
        details = ReconDetails().find_one({'reconName': query['reconName']})
        status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        if doc:
            stmtDate = doc['statementDate'].strftime("%d%m%Y")
            summaryQuery = {'reconName': query['reconName'], 'statementDate': doc['statementDate'],
                            'reconExecutionId': doc['reconExecutionId']}
            status, summary = ReconSummary().getSummary(summaryQuery)
            if not summary:
                summary = {'details': []}

            summary['sources'] = []
            summary['matchedCount'] = []
            summary['unMatchedCount'] = []
            sourceGroup = {}
            sourceGroup['defaultReport'] = {}
            for report in details['reportDetails']:
                # report['source'] = str(report['source']).replace(' ', '_')
                # if report['source'] not in summary['sources']:
                #     summary['sources'].append(report['source'])
                #     summary['matchedCount'].append()
                for i in summary['details']:
                    if i['Source'] == report['source']:
                        if report['source'] not in summary['sources']:
                            summary['sources'].append(report['source'])
                            summary['matchedCount'].append(i['Matched Count'])
                            summary['unMatchedCount'].append(i['UnMatched Count'])
                        # i['Execution Date Time'] = datetime.datetime.strptime(i['Execution Date Time'],"%d-%m-%Y")
                        #           if type(i['statementDate']) == datetime.datetime:
                        #               i['statementDate'] = datetime.datetime.strftime(i['Statement Date'], "%d-%m-%Y")
                        #               i['Execution Date Time'] = i['Execution Date Time'].strftime("%d-%m-%Y")
                        if report['reportName'] == 'Unmatched':
                            i['unMatchedReport'] = report['reportPath']
                        elif report['reportName'] == 'Matched':
                            i['matchedReport'] = report['reportPath']
                        elif report['reportName'] == report['source'] + ' ' + 'Self Match':
                            i['reversalReport'] = report['reportPath']

                if report['source'] == 'Reports':
                    if 'customReports' not in summary:
                        summary['customReports'] = []
                    summary['customReports'].append(
                        {"name": report['reportName'], 'reportPath': report['reportPath']})

                summary['statementDate'] = doc['statementDate'].strftime("%d-%m-%Y")

            # else:
            #     return False, 'No summary Found'

        else:
            return False, 'No execution found for this recon'
        return True, summary

    #  Filtered Data with advanced Search
    def getFilteredData(self, id, query):
        records = {}
        df = pandas.DataFrame()
        if 'stmtDate' in query.keys() and query['stmtDate']:
            stmtDate = datetime.datetime.strptime(str(query['stmtDate']), '%d/%m/%y').strftime("%d%m%Y")

        else:
            status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
            stmtDate = doc['statementDate'].strftime("%d%m%Y")
        status, converters = self.getConverters(query['reconName'], query['source'])

        path = hashframe.config.get('mftpath') + str(query['reconName']) + '/' + stmtDate + '/' + 'OUTPUT/' + str(
            query['reportPath'])
        if not os.path.exists(path):
            return False, "File Path Doesn't Exist"
        df = pandas.read_csv(path)

        if 'filters' in query.keys() and query['filters']:
            for expression in query['filters']:
                exec(expression)

        index = query['index']
        pageSize = query['pageSize']
        length = len(df)

        maxPages = ((length / pageSize) + 1)
        skip = (index * pageSize) - pageSize

        limit = (index * pageSize)
        if limit < 0:
            limit = len(df) + 1

        df = df[skip:limit]

        for col in df.columns:
            df[col] = df[col].fillna(self.infer_dtypes(df[col]))
        columnGrouper = self.columnDTypeGrouper(converters)

        records['data'] = df.to_dict(orient='records')
        records['maxPages'] = maxPages
        records['columns'] = [col for col in df.columns]
        records['reconName'] = query['reconName']
        records['report'] = query['reportPath']
        records['columnGrouper'] = columnGrouper
        return True, records

    # get Authorize Recoords
    def getAuthourizedRecords(self, id, query):
        status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        stmtDate = doc['statementDate'].strftime("%d%m%Y")
        path = hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/'
        details = Recons().find_one({'reconName': query['reconName']})
        sources = details['sources']
        totalDf = pandas.DataFrame()
        for source in sources:
            sourcePath = path + source + '_Authorization.csv'
            if (os.path.exists(sourcePath)):
                df = pandas.read_csv(sourcePath)
                totalDf.append(df)
        if len(totalDf) > 0:
            return True, totalDf
        else:
            return False, 'No Data Found'

    #  get Reports Data With Pagination
    def getReportData(self, id, query):
        records = {}
        status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        stmtDate = doc['statementDate'].strftime("%d%m%Y")
        status, converters = self.getConverters(query['reconName'], query['source'])
        path = hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/' + query['reportPath']
        print(path)
        if (os.path.exists(path)):
            index = query['index']
            pageSize = query['pageSize']
            length = int(subprocess.check_output("wc -l " + path.replace(' ', '\ '), shell=True).split()[0])
            maxPages = ((length / pageSize) + 1)

            skip = (index * pageSize) - pageSize
            limit = length - (index * pageSize)
            if maxPages:
                records['maxPages'] = maxPages
            # initialize headers
            with open(hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/' + query[
                'reportPath'], 'r') as file:
                reader = csv.reader(file)
                header = reader.next()
                df = pandas.read_csv(
                    hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/' + query[
                        'reportPath'],
                    skiprows=skip + 1, skipfooter=0 if limit < 0 else limit, names=header,
                    header=None,
                    engine='python')

            for col in df.columns:
                df[col] = df[col].fillna(self.infer_dtypes(df[col]))
            columnGrouper = self.columnDTypeGrouper(converters)

            if query['carryForward']:
                df['CARRY_FORWARD'] = df['CARRY_FORWARD'].astype(str)
                df = df[df['CARRY_FORWARD'] == 'Y']
            else:
                if 'CARRY_FORWARD' in df.columns and (
                        'UnMatched' in query['reportPath'] or 'Matched' in query['reportPath']):
                    df['CARRY_FORWARD'] = df['CARRY_FORWARD'].astype(str)
                    df = df[df['CARRY_FORWARD'] != 'Y']

            status, columnsDoc = ColumnConfiguration().get({'reconName': query['reconName'], 'source': query['source']})
            if status:
                df = df[columnsDoc['columns']]
            records['data'] = df.to_dict(orient='records')
            records['columns'] = [col for col in df.columns]
            records['reconName'] = query['reconName']
            records['report'] = query['reportPath']
            records['columnGrouper'] = columnGrouper
        else:
            return False, "No Files are there"
        return True, records

    def getConverters(self, reconName, source):
        doc = ColumnDataTypes().getColumnDataTypes(reconName, source)
        converters = {}
        if doc:
            for val in doc['dtypes']:
                if str(val['dtype']) != 'np.datetime64':
                    converters[val['column']] = self.typeMapper(val['dtype'])
                else:
                    converters[val['column']] = str
        else:
            logr.info('-------------------------')
            logr.info('No Column Dtypes Found')
            return False, 'No Column Dtypes Found'
        return True, converters

    # Download CustomReports
    def downloadCustomReport(self, id, query):
        status, execLog = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        if status:
            stmtDate = execLog['statementDate'].strftime("%d%m%Y")
            filepath = hashframe.config.contentDir + flask.session["sessionData"]["userId"]
            if not os.path.exists(filepath):
                os.mkdir(filepath)
            if not query.get('writeToMongo'):
                path = hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/' + \
                       query['report'][
                           'reportPath']
                if not os.path.exists(path):
                    return True, 'Report file not found'
                copyfile(path, filepath + '/' + query['report']['reportPath'])
            else:
                pass
            return True, flask.session["sessionData"]["userId"] + '/' + query['report']['reportPath']

    def columnDTypeGrouper(self, converters):
        columnGrouper = {"string": [], "numeric": []}
        for key, val in converters.items():
            if val == str:
                columnGrouper["string"].append(key)
            elif val == (np.float64 or np.int64):
                columnGrouper["numeric"].append(key)
        return columnGrouper

    def typeMapper(self, dtype):
        if dtype == 'str':
            return str
        elif dtype == 'np.float64':
            return np.float64

        elif dtype == 'np.int64':
            return np.int64
        else:
            return np.datetime64

    def infer_dtypes(self, series):
        if pandas.api.types.is_float_dtype(series):
            return 0.0
        elif pandas.api.types.is_integer_dtype(series):
            return 0
        elif pandas.api.types.is_string_dtype(series):
            return ''
        elif pandas.api.types.is_datetime64_dtype(series):
            return pandas.NaT
        else:
            np.nan

    def updateReportName(self, id, query):
        report = query['report']
        data = ReconDetails().update(
            {'reconName': query['selectedRecon'], 'reportDetails.reportPath': report['reportPath']},
            {'$set': {'reportDetails.$.reportName': report['reportName']}})
        return True, data

    def getReports(self, id, query):
        reportData = ReconDetails().find_one({'reconName': query['reconName']})
        return True, reportData

    def interFaceHelical(self, id):
        cmd = "java -jar /home/gumma/Downloads/Helical-Insight-Custom-Authentication-SSO/Encryption-Decryption.jar 'tenant=helical|username={usr}|role=reconciler'".format(
            usr=flask.session["sessionData"]["userName"])
        encryptText = subprocess.check_output(cmd, shell=True)
        text = encryptText.split('\n')[0].split('::')[1]
        url = "http://123.201.255.101:8085/hi-ee/welcome.html?authToken="
        url = url + text

        webbrowser.open_new(url)
        return True, ''

    def getHistoricalData(self, id, query):
        user = flask.session['sessionData']['userName']
        password = flask.session['sessionData']['password']
        decrypt = AesEncrypt.decrypt(hashframe.config.key, hashframe.config.iv, password)
        decrypt = decrypt.replace('/<=%+,?->/', '')
        s = requests.Session()
        a = s.post('https://erecon.com/api/login',
                   data=json.dumps({"userName": user,
                                    "password": decrypt}),
                   headers={"Content-Type": "application/json"}, verify=False)
        reconMapper = hashframe.config.reconMapper
        if a.status_code == 200:
            doc = {"accountNumber": "",
                   "executionEndDate": 0,
                   "executionStartDate": 0,
                   "exportData": True,
                   "recon_id": reconMapper[query['recon_name']]['reconId'],
                   "recon_name": reconMapper[query['recon_name']]['reconName'],
                   "statementEndDate": query['statementEndDate'],
                   "statementStartDate": query['statementStartDate'],
                   }
            headers = {'Content-Type': 'application/json'}
            data = {'query': doc}
            result = s.post('https://erecon.com/api/recon_assignment/dummy/getReconMatchedStatementDate',
                            headers=headers, data=json.dumps(data))
            result = json.loads(str(result.text))
            fileName = ''
            if result['status'] == 'ok' and result['msg']['txn_count'] > 0:
                fileName = result['msg']['fileName']
                oid = fileName.split('/')[0]
                downloadedfileName = '\ '.join(fileName.split('/')[1].split(' '))
                completeFileName = '/usr/share/nginx/www/erecon/ui/app/files/recon_reports/' + oid + '/' + downloadedfileName
                filePath = hashframe.config.contentDir + flask.session["sessionData"]["userId"]
                if not os.path.exists(filePath):
                    os.mkdir(filePath)
                cmd = 'mv ' + completeFileName + ' ' + filePath
                os.system(cmd)
                fileName = flask.session["sessionData"]["userId"] + '/' + fileName.split('/')[-1]

        return True, fileName
    # Download CustomReports
    # def downloadCustomReport(self, id, query):
    #     status, execLog = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
    #     if status:
    #         stmtDate = execLog['statementDate'].strftime("%d%m%Y")
    #         filepath = hashframe.config.contentDir + flask.session["sessionData"]["userId"]
    #         if not os.path.exists(filepath):
    #             print 'hi'
    #             os.mkdir(filepath)
    #         path = hashframe.config.get('mftpath') + query['reconName'] + '/' + stmtDate + '/' + 'OUTPUT/' + \
    #                query['report']['path']
    #         if not os.path.exists(path):
    #             return True, 'Report file not found'
    #         copyfile(path, filepath + '/' + query['report']['path'])
    #         return True, flask.session["sessionData"]["userId"] + '/' + query['report']['path']


class MatchRuleSumColumns(hashframe.MongoCollection):
    def __init__(self):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(MatchRuleSumColumns, self).__init__("matchRuleSumColumns", tasks=tasks)

    def create(self, doc):
        (status, matchRuleSumColumns) = super(MatchRuleSumColumns, self).create(doc)
        return status, matchRuleSumColumns


# Match Rule for Corresponding Recons
class MatchRuleReference(hashframe.MongoCollection):
    def __init__(self):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(MatchRuleReference, self).__init__("matchRuleReference", tasks=tasks)

    def create(self, doc):
        (status, matchRuleReference) = super(MatchRuleReference, self).create(doc)
        return status, matchRuleReference

    def get_all(self, query={}, skip=0, limit=10, orderBy=[], fields=None):
        if 'perColConditions' in query:
            query['condition'] = query['perColConditions']
            del query['perColConditions']
        return super(MatchRuleReference, self).get_all(query, skip, limit, orderBy, fields)

    def saveMatchRule(self, id, query):
        logr.info("Saving Match Rule and Processing Rules Started")

        sumColumnsDict = {}
        recon_id = query.get('reconId', '')
        # sumColumnsDict['reconName'] = query['reconName']
        # sumColumnsDict['reconProcess'] = query['reconProcess']
        sumColumnsDict['reconId'] = recon_id
        sumColumnsDict['sumColumns'] = [] if isinstance(query.get('sumColumns', []), str) else query.get('sumColumns', [])

        recondoc = Recons().find_one({'_id': bson.ObjectId(recon_id)})
        if not recondoc:
            return False, "Unable to get Recon Configuration"

        matchrulesc = MatchRuleSumColumns()
        flowsobj = Flows()

        # check if match rules sum coulmns already exists in the  MatchRuleSumColumns collection and update
        status, sumMatch = matchrulesc.get({'reconId': recon_id})

        if status:
            matchrulesc.modify(sumMatch['_id'], sumColumnsDict)
        else:
            matchrulesc.save(sumColumnsDict)
        doc = MatchRuleReference().find_one({'reconId': recon_id})

        # this section is to build the matchColumns, sumColumns. debitCredit Column from the connections made in the flowchart
        if doc and 'Rules' in doc.keys():
            columns = {}
            for rule in doc['Rules']:
                connections = rule['connections']
                nodes = rule['nodes']
                connections = self.getAllSourcePoints(connections)
                self.buildMatchAndSumCols(query, connections, columns, nodes, rule)

            # formatColumns func is to bring the rules to Nway Match input format
            columns['Rules'] = self.formatColumns(columns, query)
            # columns['reconName'] = query['reconName']
            # columns['reconProcess'] = query['reconProcess']

            # Removing wizard summary
            wizardreconsummary = WizardReconSummary()
            wizardreconsummary.delete({'reconId': recon_id})

            flowsobj.generateFlow('dummy', {'reconId': recon_id})
            flows = flowsobj.find_one({'reconId': query['reconId']})
            nodes = flows.get('nodes', [])
            if len(nodes):
                initializer = nodes[0]
                initializer['properties']['reconId'] = recon_id
                initializer['properties']['reconName'] = recondoc.get('reconName', '')
                initializer['properties']['reconProcess'] = recondoc.get('reconProcess', '')
                initializer['properties']['executionId'] = 1
                initializer['properties']['statementDate'] = datetime.datetime.now().strftime('%d-%b-%Y')
                initializer['properties']['basePath'] = hashframe.config.get('mftpath')
                # initializer['properties']['uploadFileName'] = file
                # initializer['properties']['compressionType'] = ''
                nodes[0] = initializer
                try:
                    (status, error) = FlowElements.FlowRunner(nodes).run({'wizard': True})
                    if not status:
                        return False, error
                except Exception as e:
                    print(e)
                    print(traceback.print_exc())
                    return False, "Failed to execute recon Ex:%s" % e

            doc = wizardreconsummary.find_one({'reconId': recon_id})
            if not doc:
                # Flow ran but GenerateReconSummary may not have written (e.g. no data). Insert minimal doc and return empty summary.
                minimal_doc = {
                    'reconId': recon_id,
                    'reconName': recondoc.get('reconName', ''),
                    'reconType': recondoc.get('reconProcess', ''),
                    'statementDate': initializer['properties'].get('statementDate', ''),
                    'reportName': 'ReconSummary',
                    'details': [],
                    'totalInput': 0,
                    'totalMatched': 0,
                    'totalUnmatched': 0,
                    'totalMatchedAmount': 0.0,
                    'totalUnmatchedAmount': 0.0,
                }
                try:
                    wizardreconsummary.save(minimal_doc)
                    doc = minimal_doc
                except Exception:
                    return False, "Recon run did not produce a summary. Check that sources have data and match rules are configured, or contact admin."

            source_summary = {'Source': [], 'Matched Count': [], 'UnMatched Count': [], 'Matched Amount': [],
                              'UnMatched Amount': [], 'Reversal Amount': [], 'Reversal Count': [],
                              'Carry-Forward Matched Amount': [], 'Carry-Forward Matched Count': [],
                              'Carry-Forward UnMatched Amount': [], 'Carry-Forward UnMatched Count': [],
                              'Force Matched Count': [], 'Force Matched Amount': []}
            for i in doc['details']:
                source_summary['Source'].append(i.get('Source','0'))
                source_summary['Matched Count'].append(i.get('Matched Count','0'))
                source_summary['Matched Amount'].append(i.get('Matched Amount','0'))
                source_summary['UnMatched Count'].append(i.get('UnMatched Count','0'))
                source_summary['UnMatched Amount'].append(i.get('UnMatched Amount','0'))
                source_summary['Reversal Count'].append(i.get('Reversal Count','0'))
                source_summary['Reversal Amount'].append(i.get('Reversal Amount','0'))
                source_summary['Force Matched Count'].append(i.get('Force Matched Count','0'))
                source_summary['Force Matched Amount'].append(i.get('Force Matched Amount','0'))
                source_summary['Carry-Forward Matched Count'].append(i.get('Carry-Forward Matched Count','0'))
                source_summary['Carry-Forward Matched Amount'].append(i.get('Carry-Forward Matched Amount','0'))
                source_summary['Carry-Forward UnMatched Count'].append(i.get('Carry-Forward UnMatched Count','0'))
                source_summary['Carry-Forward UnMatched Amount'].append(i.get('Carry-Forward UnMatched Amount','0'))
            source_df = pandas.DataFrame(source_summary)
            # Swap column names from 'Amount#Matched'(pivoted result) to 'Matched Amount'
            rename_mapper = {}
            for col in source_df.columns:
                if 'Count#' in col:
                    aggr, match_status = tuple(col.split('#'))
                    rename_mapper[col] = match_status + ' ' + aggr
                else:
                    rename_mapper[col] = col.rstrip('#')
            source_df.rename(columns=rename_mapper, inplace=True)
            source_dict = source_df.to_dict(orient='records')
            return True, source_dict
        else:
            return False, 'Rules Not Defined'

    def buildMatchAndSumCols(self, query, connections, columns, nodes, rule):
        connectionList = []
        columns[rule['title']] = {}
        for connection in connections:
            if connection['source'].get('isBegining', False):
                connectionList.append(connection['source']['nodeID'])
                connectionList.append(connection['dest']['nodeID'])
                connectionList = self.traverse(connections, connectionList, connection['dest']['nodeID'], dest=True)
                for node in nodes:
                    for i in connectionList:
                        if node['id'] == i:
                            if node['className'] not in columns[rule['title']]:
                                columns[rule['title']][node['className']] = {'matchColumns': [], 'sumColumns': [],
                                                                             'debitCreditColumn': []}
                                columns[rule['title']][node['className']]['groupByFunc'] = \
                                    query['sumColumns'][rule['title']][node['className']].get('groupByFunc', None)

                            if node['name'] not in columns[rule['title']][node['className']]['matchColumns']:
                                columns[rule['title']][node['className']]['matchColumns'].append(node['name'])

                            for key in ['sumColumns', 'debitCreditColumn']:
                                columns[rule['title']][node['className']][key] = self.getSumColumns(rule['title'],
                                                                                                    node['className'],
                                                                                                    query, key)
                connectionList = []

    def formatColumns(self, columns, query):
        # reconName = query['reconName']
        # reconProcess = query['reconProcess']
        reconId = query['reconId']
        rules = {}
        sourceList = []
        srcref = SourceReference()
        for key, val in columns.items():
            rules[key] = []
            for k, v in val.items():
                if not isinstance(v, dict):
                    continue
                source = {}
                srcdata = srcref.find_one({"_id": bson.ObjectId(k)})
                if k not in sourceList:
                    # source['source'] = 'filterkey.' + srcdata.get('source', '')
                    source['source'] = 'filterkey.' + str(srcdata.get('_id', ''))
                    # Getting the filters of this source
                    if srcdata and len(srcdata.get('filters', [])) == 0 and len(srcdata.get('enrichColumnsData', [])) == 0:
                        # source['source'] = srcdata.get('source', '')
                        source['source'] = str(srcdata.get('_id', ''))

                    sourceList.append(k)
                else:
                    source['source'] = 'results.' + srcdata.get('source', '')

                source['sourceTag'] = srcdata.get('source', '')
                source['dropDuplicates'] = v.get('dropDuplicates', False)
                source['ruleFilters'] = v.get('rulefilters', [])
                source['columns'] = {}
                source['columns']['sumColumns'] = v['sumColumns']
                source['columns']['debitCreditColumn'] = v['debitCreditColumn']
                #source['columns']['matchColumns'] = v['matchColumns']
                source['columns']['matchColumns'] = []
                for a in v['matchColumns']:
                    if a not in source['columns']['matchColumns']:
                        source['columns']['matchColumns'].append(a.strip())
                rules[key].append(source)
        return rules

    def traverse(self, connections, connectionList, conid, dest):
        for connection in connections:
            if dest and conid in connection['source']['nodeID']:
                if not connection['dest'].get('isEnd', False):
                    connectionList.append(connection['dest']['nodeID'])
                    self.traverse(connections, connectionList, connection['dest']['nodeID'], dest=False)
                else:
                    connectionList.append(connection['dest']['nodeID'])
                    return connectionList
            else:
                if conid in connection['source']['nodeID']:
                    self.traverse(connections, connectionList, connection['source']['nodeID'], dest=True)
        return connectionList

    def getAllSourcePoints(self, connections):
        for index, Sconnection in enumerate(connections):
            isBegining = True
            isEnd = True
            for connection in connections:
                if Sconnection['source']['nodeID'] == connection['source']['nodeID']:
                    continue
                if Sconnection['source']['nodeID'] == connection['dest']['nodeID']:
                    isBegining = False
                if Sconnection['dest']['nodeID'] == connection['source']['nodeID']:
                    isEnd = False
            if isBegining:
                connections[index]['source']['isBegining'] = True
            if isEnd:
                connections[index]['dest']['isEnd'] = True
        return connections

    def getSumColumns(self, ruleName, source, query, key):
        sumColumns = MatchRuleSumColumns().find_one({'reconId': query['reconId']})

        doc = {'sumColumns': 'sumColumns', 'debitCreditColumn': 'debitColumns'}
        if doc[key] in sumColumns['sumColumns'][ruleName][source].keys():
            return sumColumns['sumColumns'][ruleName][source][doc[key]]
        else:
            return []

    def getValues(self, obj={}, ref='', sep='.', default=None):
        for key in ref.split(sep):
            if obj is not None and key in obj.keys():
                obj = obj[key]
            elif default is not None:
                return default
            else:
                raise KeyError('Key "%s" not found in input object' % key)
        return obj

    def setValues(self, obj={}, ref='', set_value='', sep='.'):
        keys = ref.split(sep)
        count = 1
        for x in keys:
            if count <= len(keys) - 1:
                if x in obj:
                    continue
                else:
                    obj[x] = {}
                count += 1
        if keys:
            exec("obj['" + "']['".join(keys) + "'] = set_value")
        else:
            raise KeyError('Ref keys cannot be empty %s' % ref)

    def filter(self, df, expressions, payload={}, resultkey=''):
        if payload:
            payload[resultkey + "@BeforeFilter"] = len(df)
        for expression in expressions:
            try:
                payload[resultkey + "@BeforeFilter " + expression] = len(df)

                # check to avoid "ValueError: cannot set a frame with no defined index and a scalar"
                if isinstance(df, pandas.DataFrame) and df.empty:
                    continue

                exec(expression)
                payload[resultkey + "@AfterFilter " + expression] = len(df)
            except Exception as e:
                print(e)
                raise ValueError('Error Evaluting expression %s' % expression)

        return df

    def downloadReports(self, id, query):
        userid = flask.session["sessionData"]["userId"]
        zippath = '/opt/ngerecon/wizard/wizard-ui/files/Outputs/' + userid
        if not os.path.exists(zippath):
            os.makedirs(zippath)
        fname = query['reconName'] + '.zip'
        zipfilename = os.path.join(zippath, fname)

        outPutPath = os.path.join(hashframe.config.get('mftpath'), 'OUTPUT', query.get('reconId', ''), 'wizard')
        if os.path.exists(outPutPath):
            zipf = zipfile.ZipFile(zipfilename, 'w', zipfile.ZIP_DEFLATED)
            files = os.listdir(outPutPath)
            for file in files:
                zipf.write(outPutPath + os.sep + file, os.path.basename(outPutPath + os.sep + file))

            return True, userid + '/' + fname
        return False, "Failed to generate Report"

    def getSelectedColumns(self, id, query):
        nodeIds = []
        sourceSelectedColumns = {}
        reconId = query['reconId']
        status, flows = MatchRuleReference().get({'reconId': reconId})
        status1, doc = MatchRuleSumColumns().get({'reconId': reconId})
        for rule in flows['Rules']:
            sourceSelectedColumns[rule['title']] = {}
            for conn in rule['connections']:
                nodeIds.append(conn['source']['nodeID'])
                nodeIds.append(conn['dest']['nodeID'])
            for node in rule['nodes']:
                if node['id'] in nodeIds:
                    if node['className'] not in sourceSelectedColumns[rule['title']]:
                        sourceSelectedColumns[rule['title']][node['className']] = {'columns': [],
                                                                                   'source': node['className']}
                    if node['name'] not in sourceSelectedColumns[rule['title']][node['className']]['columns']:
                        sourceSelectedColumns[rule['title']][node['className']]['columns'].append(node['name'])

                    if status1 and doc and 'sumColumns' in doc and isinstance(doc['sumColumns'], dict):
                        sourceSelectedColumns[rule['title']][node['className']]['sumColumns'] = doc['sumColumns'].get(
                            rule['title'], {}).get(
                            node['className'], {}).get('sumColumns', [])

                        sourceSelectedColumns[rule['title']][node['className']]['debitColumns'] = doc['sumColumns'].get(
                            rule['title'], {}).get(
                            node['className'], {}).get('debitColumns', [])

            sourceSelectedColumns[rule['title']]['souces'] = list(sourceSelectedColumns[rule['title']].keys())
        return True, sourceSelectedColumns


# create A flow of a recon
class Flows(hashframe.MongoCollection):
    def __init__(self):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(Flows, self).__init__("flows", tasks=tasks)

    def create(self, doc):
        (status, flows) = super(Flows, self).create(doc)
        return status, flows

    def generateFlow(self, id, query):
        # reconName = query['reconName']
        # reconProcess = query['reconProcess']
        reconId = query.get('reconId', '')
        self.obj = hashframe.config.get('nodestemplate')

        # check if default nodes exist write
        doc = self.find_one({"reconId": reconId})
        if doc:
            self.remove({"reconId": reconId})
        sourceDict = list(SourceReference().find({'reconId': reconId}))
            
        flow = self.getDefaultNodes(query, sourceDict)
        flow = self.loadCarryFwd(flow, sourceDict)
        rules = self.getRules(query)
        for rule, sources in rules['Rules'].items():
            flow = self.getNodeForNway(flow, sources, rules.get(rule, {}))

        # ProcessData(This will segregate the matched and unmatched data for each source)
        flow['nodes'].append(self.obj['ProcessData'])

        # GenerateSummary
        flow['nodes'].append(self.obj['GenerateReconSummary'])

        # Adding DataFiller if generating reports
        flow['nodes'].append(self.obj['DataFiller'])

        # ElasticDumpData(To insert data to elastic search)
        flow['nodes'].append(self.obj['ElasticDumpData'])

        # ReconMetaInfo
        flow['nodes'].append(self.obj['ReconMetaInfo'])

        flow = self.getPostNodes(flow)
        flow['reconId'] = reconId
        self.save(flow)

        return True, 'Flow generated Successfully'

    def getDefaultNodes(self, query, sourceDict):
        flow = self.generateConnection(query)
        self.obj['Initializer']['properties']['reconName'] = "abc" #query['reconName']
        self.obj['Initializer']['properties']['reconProcess'] = "abc" #query['reconProcess']
        flow['nodes'] = []
        flow['nodes'].append(self.obj['Initializer'])
        flow = self.generateConnection(flow)
        count = 0
        # source filter count map
        sfcmap = {}
        srcidnamemap = {}
        # need to add masterdata source only once even if master data is used multiple times
        addedmasterdata = []
        for eachSource in sourceDict:
            srcidnamemap[str(eachSource['_id'])] = eachSource['source']
            # checking if masterdata merge is required for this source
            if eachSource.get('masterMergeData', []):
                for mmd in eachSource['masterMergeData']:
                    mastersourcename = mmd.get('source', '')
                    if mastersourcename in addedmasterdata:
                        continue
                    ml = copy.deepcopy(self.obj['PreLoader'])
                    ml['properties']['sourceType'] = 'masterdata'
                    ml['properties']['source'] = mastersourcename
                    ml['properties']['resultkey'] = mastersourcename
                    flow['nodes'].append(ml)
                    addedmasterdata.append(mastersourcename)

            pl = copy.deepcopy(self.obj['PreLoader'])
            # Inserting the source name
            # pl['properties']['source'] = eachSource.get('source', '')
            pl['properties']['source'] = str(eachSource.get('_id', ''))
            # pl['properties']['resultkey'] = 'preloader'+str(count)
            pl['properties']['resultkey'] = str(eachSource.get('_id', ''))
            flow['nodes'].append(pl)

        def addFilterElements(eachSource, count):
            # Adding Filters of the source into flow
            # sourcename = eachSource.get('source', '')
            sourcename = str(eachSource.get('_id', ''))
            sfcmap[sourcename] = len(eachSource.get('filters', []))
            for index, eachFilter in enumerate(eachSource.get('filters', [])):
                # If Vlookup in filters add the vlookup
                if eachFilter.lower() == 'vlookup':
                    addVlookup(eachSource, count)
                    continue

                fe = copy.deepcopy(self.obj['FilterExecutor'])
                fe['properties']['filter'] = eachFilter
                if index == 0:
                    fe['properties']['source'] = sourcename
                else:
                    fe['properties']['source'] = 'filterkey' + '.' + sourcename
                fe['properties']['resultkey'] = "filterkey" + '.' + sourcename
                flow['nodes'].append(fe)
                count += 1

        def addVlookup(eachSource, count):
            for ecd in eachSource.get('enrichColumnsData', []):
                vlook = copy.deepcopy(self.obj['VLookup'])
                dataFields = []
                lookupFields = []
                keycols = ecd.get('keyColumns', [])
                for kc in keycols:
                    dataFields.append(kc['dataFields'])
                    lookupFields.append(kc['lookupFields'])
                print('######')     
                print(ecd)    
                sourcename = eachSource.get('_id', '')
                #ecdsrc = srcidnamemap.get(ecd.get('_id', ''), '')
                ecdsrc = ecd.get('source', '')
                vlook['properties']['data'] = sourcename if sfcmap.get(sourcename, 0) == 0 else 'filterkey.' + sourcename
                vlook['properties']['lookup'] = ecdsrc if sfcmap.get(ecd['source'], 0) == 0 else 'filterkey.' + ecdsrc
                vlook['properties']['dataFields'] = dataFields
                vlook['properties']['lookupFields'] = lookupFields
                vlook['properties']['includeCols'] = [h.strip() for h in ecd.get('enrichColumns', [])]
                vlook['properties']['resultkey'] = 'filterkey.' + sourcename
                flow['nodes'].append(vlook)
                count += 1

        # Adding VLookup Flow Element if enrichColumnsData is available
        for eachSource in sourceDict:
            # Adding Filters of the source into flow
            sourcename = eachSource.get('_id', '')
            print(sourcename)
            sfcmap[sourcename] = len(eachSource.get('filters', []))
            srcfilters = eachSource.get('filters', [])
            if 'vlookup' in srcfilters:
                addFilterElements(eachSource, count)
            else:
                addFilterElements(eachSource, count)
                addVlookup(eachSource, count)

        return flow
    
    def loadCarryFwd(self, flow, sources):
        obj = hashframe.config.get('nodestemplate') or {}
        carryfwd = obj.get('LoadCarryFwd')
        if not carryfwd:
            return flow

        for src in sources:
            srccarryfwd = copy.deepcopy(carryfwd)
            srccarryfwd['properties']['source'] = 'filterkey.'+str(src['_id'])
            srccarryfwd['properties']['resultkey'] = 'filterkey.'+str(src['_id'])
            flow['nodes'].append(srccarryfwd)

        return flow

    def getNodeForNway(self, flow, sources, ruledata):
        obj = hashframe.config.get('nodestemplate')
        flow = self.generateConnection(flow)

        matchElement = obj['NWayMatch']
        if len(sources) == 1:
            matchElement = obj['SingleSideMatch']

        matchElement['properties']['sources'] = sources
        matchElement['properties']['matchColumn'] = ruledata.get('matchColumn', False)
        matchElement['properties']['processAllRecords'] = ruledata.get('processAllRecords', False)
        matchElement['properties']['isToleranceMatch'] = ruledata.get('isToleranceMatch', False)
        matchElement['properties']['toleranceValue'] = ruledata.get('toleranceValue', None)
        matchElement['properties']['isBucketMatch'] = ruledata.get('isBucketMatch', False)
        matchElement['properties']['bucketside'] = ruledata.get('bucketside', '')
        matchElement['properties']['matchDuplicateRecords'] = ruledata.get('matchDuplicateRecords', False)
        flow['nodes'].append(matchElement)
        return flow

    def generateConnection(self, flow):
        connection = {"dest": {"nodeID": "", "connectorIndex": 0},
                      "source": {"nodeID": "", "connectorIndex": 0}}
        if not 'connections' in flow:
            flow['connections'] = []
            connection['source']['nodeID'] = 1000
            connection['dest']['nodeID'] = connection['source']['nodeID'] + 1
        else:
            connectionId = flow['connections'][len(flow['connections']) - 1]['dest']['nodeID']
            connection['source']['nodeID'] = connectionId
            connection['dest']['nodeID'] = connection['source']['nodeID'] + 1

        flow['connections'].append(connection)
        return flow

    def getPostNodes(self, flow):
        if self.obj:
            if self.obj.get('DumpData'):
                flow['nodes'].append(self.obj['DumpData'])
            if self.obj.get('MailSender'):
                flow['nodes'].append(self.obj['MailSender'])
        flow = self.assignIdToNodes(flow)

        return flow

    def assignIdToNodes(self, flow):
        idList = []
        nodeList = []
        for connection in flow['connections']:
            idList.extend([connection['source']['nodeID'], connection['dest']['nodeID']])
        #idList = list(set(idList))
        reqDiff  = abs(len(idList)-len(flow['nodes']))
        startVal = idList[-1]
        for i in range(0,reqDiff):
            idList.append(startVal+1)
            startVal += 1

        for id, node in zip(idList, flow['nodes']):
            node['id'] = str(id)
            nodeList.append(node)
        flow['nodes'] = nodeList
        return flow

    def getRules(self, query):
        doc = MatchRuleReference().find_one({'reconId': query['reconId']})
        if doc and 'Rules' in doc.keys():
            columns = {}

            for rule in doc['Rules']:
                connections = rule['connections']
                nodes = rule['nodes']
                connections = MatchRuleReference().getAllSourcePoints(connections)
                connectionList = []
                columns[rule['title']] = {}
                for connection in connections:
                    if connection['source'].get('isBegining', False):
                        connectionList.append(connection['source']['nodeID'])
                        connectionList.append(connection['dest']['nodeID'])
                        connectionList = MatchRuleReference().traverse(connections, connectionList,
                                                                       connection['dest']['nodeID'],
                                                                       dest=True)
                        for node in nodes:
                            for i in connectionList:
                                if node['id'] == i:
                                    if node['className'] not in columns[rule['title']]:
                                        columns[rule['title']][node['className']] = {'matchColumns': [],
                                                                                     'sumColumns': [],
                                                                                     'debitCreditColumn': []}
                                    columns[rule['title']][node['className']]['matchColumns'].append(node['name'])
                                    for key in ['sumColumns', 'debitCreditColumn']:
                                        columns[rule['title']][node['className']][
                                            key] = MatchRuleReference().getSumColumns(
                                            rule['title'], node['className'], query, key)

                                    # Removing sumColumns from Match Columns
                                    for col in columns[rule['title']][node['className']]['sumColumns']:
                                        if col in columns[rule['title']][node['className']]['matchColumns']:
                                            columns[rule['title']][node['className']]['matchColumns'].remove(col)
                        connectionList = []
                rulefilters = rule.get('filters', {})
                ruledropduplicates = rule.get('dropDuplicates', {})
                for k,v in rulefilters.items():
                    if k in columns[rule['title']]:
                        columns[rule['title']][k]['rulefilters'] = v
                for k,v in ruledropduplicates.items():
                    columns[rule['title']][k]['dropDuplicates'] = v
                columns[rule['title']]['matchColumn'] = rule.get('matchColumn', '')
                columns[rule['title']]['processAllRecords'] = rule.get('processAllRecords', False)
                columns[rule['title']]['isToleranceMatch'] = rule.get('isToleranceMatch', False)
                columns[rule['title']]['toleranceValue'] = rule.get('toleranceValue', None)
                columns[rule['title']]['isBucketMatch'] = rule.get('isBucketMatch', False)
                columns[rule['title']]['bucketside'] = rule.get('bucketside', '')
                columns[rule['title']]['matchDuplicateRecords'] = rule.get('matchDuplicateRecords', False)

            columns['Rules'] = MatchRuleReference().formatColumns(columns, query)
            return columns

