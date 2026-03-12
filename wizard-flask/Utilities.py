import hashframe
logr = hashframe.logger.Logger.getInstance("utilities")

import os
import bson
import json
import flask
import shutil
import pymongo
import datetime
import traceback
import subprocess
import numpy as np
import pandas as pd
from flask import request
from pandas.api.types import *
from pymongo import MongoClient


# Recon Processes information collection
class ReconProcess(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ReconProcess, self).__init__("reconProcessDetails", hideFields)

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
        query['partnerId'] = "54619c820b1c8b1ff0166dfc"
        query['isLicensed'] = False
        doc = ReconProcess().save(query)
        return True, 'Uploaded'

    def getJobProcess(self, id, query):
        status, doc = ReconExecDetailsLog().getLatestExeDetails(query['reconName'])
        if doc:
            doc['statementDate'] = doc['statementDate'].strftime("%d%m%Y")
        return True, doc


class Utilities:
    def __init__(self):
        pass

    def get_id(self, dummy):
        return True, str(bson.ObjectId())

    def getNextSeq(self):
        mongo_db = pymongo.MongoClient(hashframe.config.get('mongoHost'))[hashframe.config.get('dbName')]
        sequenceGenObj = mongo_db["sequenceGenerator"].find_one({"seqName": "reconExecutionSeq"})
        if sequenceGenObj is None:
            executionId = 1
            mongo_db['sequenceGenerator'].insert({"seqName": "reconExecutionSeq", "seq": 1})
        else:
            executionId = int(sequenceGenObj['seq'])
            mongo_db["sequenceGenerator"].update({"seqName": "reconExecutionSeq"},
                                                 {"$set": {"seq": executionId + 1}})

        return str(executionId)

    def getUtcTime(self, convertDate=None, resetSeconds=False):
        if convertDate is None:
            convertDate = datetime.datetime.utcnow()
        if resetSeconds:
            convertDate = convertDate.replace(second=0)

        ts = int(datetime.datetime.now().replace(second=0).strftime("%s"))
        utc_offset = datetime.datetime.fromtimestamp(ts) - datetime.datetime.utcfromtimestamp(ts)
        return int(convertDate.now().strftime("%s")) - utc_offset.seconds

    def getPreviousJobDoc(self, reconId):
        mongo_db = MongoClient('localhost')['erecon']
        doc = mongo_db['recon_execution_details_log'].find({'RECON_ID': reconId,
                                                            'PROCESSING_STATE_STATUS': 'Matching Completed'}).sort(
            [('RECON_EXECUTION_ID', -1)])
        doc = list(doc)
        if doc is not None and len(doc):
            doc = doc[0]
        if len(doc) == 0:
            doc = None
        return doc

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

        return obj

    def infer_dtypes(self, series):
        if pd.api.types.is_float_dtype(series):
            return 0.0
        elif pd.api.types.is_integer_dtype(series):
            return 0
        elif pd.api.types.is_string_dtype(series):
            return ''
        elif pd.api.types.is_datetime64_dtype(series):
            return pd.NaT
        else:
            return np.nan

    def upload(self, id=None):
        uniqueId = str(bson.ObjectId())
        mftPath = os.path.join(hashframe.config.get('mftpath'))
        masterdataname = flask.request.form.get('masterDataName', '')
        sourceName = flask.request.form.get('sourceName', '')
        structureFile = flask.request.form.get('structureFile','')
        template = flask.request.form.get('TEMPLATE','')

        if masterdataname:
            datapath = os.path.join(mftPath, 'masterdata', uniqueId)
        elif template:
            datapath = os.path.join(mftPath, 'templates', uniqueId)
        elif structureFile:
            datapath = os.path.join(mftPath, 'structureFile', uniqueId)
        else:
            datapath = os.path.join(mftPath, 'sources', uniqueId)

        if id and id == 'filter':
            datapath = os.path.join(mftPath, 'filters')

        if not os.path.exists(datapath):
            os.makedirs(datapath)

        filename = flask.request.files['file'].filename
        finalfilename = os.path.join(datapath, filename)
        # if os.path.exists(finalfilename):
        #     print("File already present so not uploading:%s" % finalfilename)
        #     return True, id

        print("Upload file saving to:%s" % finalfilename)
        flask.request.files['file'].save(finalfilename)

        return True, uniqueId

    def upload_recon_files(self, id):
        try:
            params = json.loads(request.form['data'])
            stmt_date = params['statementDate']

            contentDir = os.path.join(hashframe.config.get('contentDir'))
            if not os.path.exists(contentDir):
                os.makedirs(contentDir)

            if not os.path.exists(hashframe.config.get('mftpath') + params['reconName']):
                os.makedirs(hashframe.config.get('mftpath') + params['reconName'])

            request.files['file'].save(os.path.join(contentDir, id))
            logr.info("File Uploaded : %s" % os.path.join(contentDir, id))
            logr.info(hashframe.config.get('mftpath') + '/' + params['reconName'])

            print("COPIED to:%s" % hashframe.config.get('mftpath') + params['reconName'])
            print(shutil.copyfile(os.path.join(contentDir, id), hashframe.config.get('mftpath') + params['reconName'] + '/' + id))

            statementDate = datetime.datetime.strptime(stmt_date, '%d/%m/%Y')

            # create upstart script & init
            init_service = '_'.join(params['reconName'].split())
            fname = "/etc/systemd/system/%s" % init_service + '_RJob.service'
            if os.path.exists(fname):
                return False, "Previous Job in progress, please wait until it completes."

            with open(fname, "w") as f:
                lines = list()
                lines.append('[Unit]\n')
                lines.append("Description=Recon Job\n")
                lines.append("After=network.target\n\n")
                lines.append("[Service]\n")
                lines.append("User=root\n")
                lines.append("WorkingDirectory=/opt/smartrecon\n")
                lines.append('Environment="HASH_MODE=dev"\n')
                pre = "truncate -s 0 {dir}/error_logs/{logFile}_Log.log \n".format(dir=hashframe.config.contentDir,
                                                                                   logFile=params['reconName'])

                cmd = "{envPath} {flowRunner} {reconName} {stmtDate} {reportFile} > {dir}error_logs/{logFile}_Log.log\n".format(
                    envPath=hashframe.config.envPath, flowRunner=hashframe.config.flowRunner,
                    stmtDate=statementDate.strftime('%d-%b-%Y'), reconName=params['reconName'],
                    reportFile=request.files['file'].filename, dir=hashframe.config.contentDir,
                    logFile=params['reconName'])
                #lines.append("ExecStartPre=%s" % pre)
                lines.append("ExecStart=%s" % cmd)
                #lines.append("ExecStop=/bin/rm -f %s\n" % fname)
                f.writelines(lines)

            logr.info('=================================== UP-Start Job ===================================')
            logr.info('Execution Command')
            logr.info(cmd)

            os.system('systemctl daemon-reload')
            os.system('systemctl start "%s_RJob.service"' % init_service)
            logr.info("====================================================================================")
            os.remove(contentDir + '/' + id)

            return True, "Recon Job Initiated, please wait."
        except Exception as e:
            print(traceback.format_exc())
            return False, 'Internal Error, Contact Admin.'

    def execution(self, command):
        childProcess = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        close_fds=True)
        out, err = childProcess.communicate()
        status = childProcess.returncode
        return status
