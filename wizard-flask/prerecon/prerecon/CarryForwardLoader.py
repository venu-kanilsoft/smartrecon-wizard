import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import os
import pymongo
import datetime
import numpy as np
import pandas as pd
from . import FeedLoader


class CarryForwardLoader(FeedLoader):
    def __init__(self):
        self.params = {"feedParams": {'feedformatFile': ""}}

    def getType(self):
        return "CarryForward"

    def loadFile(self, fileNames=[], params={}):
        payload = params['payload']
        properties = params['properties']
        mftpath = hashframe.config.get('mftpath')
        reconId = payload['reconId']
        srcname = payload['sourceIdNameMap'][properties['sourceName'].split('.')[1]]
        cf_data_path = "{mft}/OUTPUT/{reconId}/{stmtDate}/{source}_UnMatched.csv".format(mft=mftpath,
                                                                                         reconId=reconId,
                                                                                         stmtDate=payload['prevStmtDate'],
                                                                                         source=srcname)

        if not os.path.exists(cf_data_path):
            logger.info('Carry forward data path "%s" does not exists' % cf_data_path)
            return pd.DataFrame()

        logger.info('-----------------------------------------------')
        logger.info("Loading carry forward from file : %s" % cf_data_path)

        date_cols = [col for col, dtype in properties['dtypes'].items() if dtype == np.datetime64]
        properties['dtypes'] = {k: eval('str') if v == np.datetime64 else v for k, v in
                                properties['dtypes'].items()}
        # changing STATEMENT_DATE and CREATED_DATE as str
        properties['dtypes']['STATEMENT_DATE'] = eval('str')
        properties['dtypes']['CREATED_DATE'] = eval('str')
        cf_data = pd.read_csv(cf_data_path, header=0, converters=properties['dtypes'])
        cf_data['STATEMENT_DATE'] = cf_data['STATEMENT_DATE'].apply(lambda x: int(datetime.datetime.strptime(x, '%d-%m-%Y').timestamp()*1000))
        cf_data['CREATED_DATE'] = cf_data['CREATED_DATE'].apply(lambda x: int(datetime.datetime.strptime(x, '%d-%m-%Y').timestamp()*1000))

        # Remove Status Columns, to be updated by NWay Matcher & Self Matcher
        cf_data.drop(columns=[col for col in cf_data if ' Match' in col], errors='ignore', inplace=True)
        for col in date_cols:
            cf_data[col] = pd.to_datetime(cf_data[col], format="%d-%m-%Y %H:%M:%S", errors='raise')

        # renaming to original column names
        mongohost = hashframe.config.get('mongoHost')
        dbName = hashframe.config.get('dbName')
        mclient = pymongo.MongoClient(mongohost)[dbName]

        sourcestructure = mclient['sourceReference'].find_one({"reconId": reconId, "source": srcname})
        rename = {}
        if sourcestructure:
            feeddetails = sourcestructure.get('feedDetails')
            for fd in feeddetails:
                if fd['required']:
                    rename[fd['UIDisplayName']] = fd['fileColumn']
        cf_data.rename(columns=rename, inplace=True)

        logger.info('Total Records In CarryForward File : %s' % str(len(cf_data)))
        logger.info('-----------------------------------------------')
        return cf_data
