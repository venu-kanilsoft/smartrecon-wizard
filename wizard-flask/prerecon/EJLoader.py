import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")
import os
import xlrd
import traceback
import numpy as np
import pandas as pd
from . import FeedLoader

config = {'startKey': 'TRANSACTION START',
          'endKey': 'TRANSACTION END',
          # 'mftPath': '/home/gumma/Downloads/Algofusion POC/Required data ATM And Network Recon/EJ Reports/Mar 2019/01032019/',
          'tranTypes': ['WITHDRAWAL', 'BALANCE INQUIRY']
          }

class EJLoader(FeedLoader):
    def getType(self):
        return "CSV"

    def loadFile(self, fileNames, params):
        filepath = hashframe.config.get('mftpath')+'structureFile/'+params['structureid']+'/'+params['structureFileName']
        print ("*"*100)
        print (params)
        print (filepath)
        if os.path.exists(filepath):
            feed_format = pd.read_csv(filepath)
            columnNames = feed_format['fileColumn'].tolist()
            dateColumns = feed_format[feed_format['dataType'] == 'np.datetime64'][['fileColumn', 'datePattern']].to_dict(
                orient='records')

            # force date-time columns as string (numeric date will inferred as floats if there are blanks in read_csv)
            feed_format['dataType'] = feed_format['dataType'].str.replace('np.datetime64', 'str')

            data_types = feed_format[feed_format['dataType'] != ''].set_index(feed_format['fileColumn'])[
                'dataType'].to_dict()
            data_types = {col: eval(dtype) for col, dtype in data_types.iteritems()}

            # while loading carry forward records, check if any derived columns defined format accordingly
            data_types.update(params.get('derivedCols', {}))
        else:
            raise "Structure File is not there."

        df = pd.DataFrame(columns=columnNames)
        allAtmData = []
        for fileName in fileNames:
            print fileName
            try:
                reqLines = []
                transactionStart = False
                transactionEnd = False
                status, atmData = self.extractData(fileName)
                # print atmData
                # sampledf = pd.DataFrame(atmData)
                # sampledf.to_csv('/tmp/sampledata.csv')
                # print len(sampledf)
                # exit()
                if status:
                    allAtmData.extend(atmData)
            except Exception as e:
                print e


        allAtmData = pd.DataFrame(allAtmData)
        allAtmData.replace(to_replace=r'[^\x00-\x7F]+', value='', regex=True, inplace=True)
        allAtmData.to_csv('/tmp/sample.csv')

        # print len(allAtmData[allAtmData['CARD NO'].startswith == 'Onus'])
        allAtmData['TRANSACTION_REMARKS'] = ''
        allAtmData.loc[allAtmData['RSP CODE'] == '58', ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILURE','UNABLE TO DISPENSE CASH']
        allAtmData.loc[
            allAtmData['RSP CODE'].isin(['92', '91']), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] =['FAILURE','CURRENTLY SERVICES ARE UNAVAILABLE']
        allAtmData.loc[allAtmData['RSP CODE'].isin(
            ['E3', '30', '63', 'P1']), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILURE','THE TRANSACTION COULD NOT BE COMPLETED']
        allAtmData.loc[
            allAtmData['RSP CODE'].isin(['34', '36']), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILURE','DECLINED FROM FINANCIAL INSTITUTION']
        allAtmData.loc[(allAtmData['RSP CODE'] == '00') & (
                    allAtmData['TRANSACTION_STATUS'] != 'ERROR FOUND'), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['SUCCESS','SUCCESSFUL TRANSACTION']

        # allAtmData.loc[(allAtmData['RSP CODE']=='00') & (allAtmData['Tran Type']=='WITHDRAWAL'),'TRANSACTION_STATUS'] = 'CASH TAKEN'

        allAtmData.loc[allAtmData['RSP CODE'] == '20', ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILED','THE TRANSACTION COULD NOT BE COMPLETED']
        allAtmData.loc[allAtmData['RSP CODE'] == '52', ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILED','AN INVALID ACCOUNT WAS SELECTED']
        allAtmData.loc[
            (allAtmData['RSP CODE'] == '59'), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILED','DECLINED CONTACT YOUR NEAREST UTKARSH BRANCH']
        allAtmData.loc[
            (allAtmData['RSP CODE'] == '68'), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILED','YOUR FINANCIAL INSTITUTION IS UNAVAILABLE']
        allAtmData.loc[
            (allAtmData['RSP CODE'] == '75'), ['TRANSACTION_STATUS','TRANSACTION_REMARKS']] = ['FAILURE','THE MAXIMUM PIN TRIES WAS EXCEEDED']

        allAtmData['UNIQUE TRAN NO'] = allAtmData['UNIQUE TRAN NO'].str.lstrip('0')
        allAtmData['UNIQUE RRN NO'] = allAtmData['UNIQUE RRN NO'].str.lstrip('0')
        allAtmData['Amount'].fillna(0, inplace=True)
        df = allAtmData.copy()
        logger.info('Total Records In CSV File : %s' % str(len(df)))
        # params['payload'][sourceName + '_' + 'rawData'] = df
        # df = df[(df['CardType'] == 'Onus') & (df['Tran Type'] == 'WITHDRAWAL')]

        df.to_csv('/tmp/ejLoaded.csv')
        df.loc[df['FROM ACCT NO']== 'SAVINGS','TRANSACTION_REMARKS'] = 'THE TRANSACTION COULD NOT BE COMPLETED'
        if 'loadtype' in params and params['loadtype'] == 'initial':
            df=df[0:500]
        return True, df

    def extractData(self, file):
        reqLines = []
        transactionStart = False
        transactionEnd = False
        try:
            with open(file, 'r')as f:

                allData = []
                lines = f.read().splitlines()

                for line in lines:
                    if config['startKey'] in line:
                        transactionStart = True
                    if config['endKey'] in line:
                        transactionEnd = True

                    if transactionStart and not transactionEnd:
                        reqLines.append(line)

                    if transactionEnd:
                        reqLines.append(line)
                        parsedData = self.parseRequiredDetails(reqLines, file)

                        if len(parsedData) > 0:
                            allData.append(parsedData)
                        reqLines = []
                        transactionStart = False
                        transactionEnd = False

                if len(allData):
                    allData = pd.DataFrame(allData)

                    GlAtmDetails = self.db['GlWiseAtmDetails'].find_one({'ATM Id': file.split('/')[-1].split('_')[0]}, {'_id': 0})


                    if GlAtmDetails:
                        for key, value in GlAtmDetails.items():
                            allData[key] = value
                    else:
                        allData['ATM Id'] = file.split('/')[-1].split('_')[0]
                    allData['CardType'] = 'Offus'
                    for iin in ['508524', '608014']:
                        allData.loc[allData['CARD NUMBER'].str.startswith(iin, na=False), 'CardType'] = 'Onus'

                        # allData.loc[~allData['CARD NUMBER'].str.startswith(iin, na=False), 'CardType'] = 'Offus'

                    return True, allData.to_dict(orient='records')
                else:
                    return False, []
        except Exception as e:
            print(e)

    def parseRequiredDetails(self, reqLines, file):
            data = {}
            cashTaken = False
            if len(reqLines) == 2:
                return data
            for index, line in enumerate(reqLines):
                if 'EMV AID' in line:
                    data['CARD NUMBER'] = line.split('/')[1].strip(' ').split(' ')[0]

                if 'TERMINAL ID' in line:
                    for tranType in config['tranTypes']:
                        if tranType in reqLines[index + 3]:
                            data['Tran Type'] = tranType
                            continue
                if 'DATE & TIME' in line:
                    data['DATE & TIME'] = line.split(':', 1)[1].replace('\\', '-').strip(' ')

                # if 'CASH PRESENTED' in line:
                #     print(reqLines[index - 1].split(';'))
                if 'SET PIN TRANSACTION' in line:
                    data['Tran Type'] = 'SET PIN TRANSACTION'
                    data['TRANSACTION_STATUS'] = 'SUCCESS'
                    data['TRANSACTION_REMARKS'] = 'SUCCESSFUL TRANSACTION'
                if 'RSP CODE' in line:
                    respDetails = line.split(':')[1].strip(' ').split(' ')
                    data['RSP CODE'] = respDetails[0][:2]
                    if 'Tran Type' in data and data['Tran Type'] == 'WITHDRAWAL':
                        if len(respDetails) > 1:
                            data['Amount'] = respDetails[1].strip('RS.')
                    if 'Amount'  not in data:
                        if 'AMOUNT' in reqLines[index-7]:
                            data['Amount'] = reqLines[index-7].split()[2]
                            sampleList = reqLines
                            for ind,li  in enumerate(sampleList):
                                if 'CHECK' in li:
                                    if 'CURRENTLY' in sampleList[ind+1]:
                                        data['TRANSACTION_REMARKS'] = sampleList[ind+1]+sampleList[ind+2]+sampleList[ind+3]
                                    else:
                                        data['TRANSACTION_REMARKS'] = sampleList[ind+1]
                if 'FROM ACCT NO' in line:
                    data['FROM ACCT NO'] = line.split(':')[1].strip('')

                if 'AVAIL:' in line.replace(' ', ''):
                    data['AVAILABLE BALANCE'] = line.split(':')[1].strip(' RS.')

                if 'LEDGER' in line:
                    data['LEDGER BALANCE'] = line.split(':')[1].strip(' RS.')
                    # print(data)

                if 'TRACK 2 DATA:' in line and 'CARD NUMBER' not in data:
                    if line.split('TRACK 2 DATA:')[1].strip(' ') != '':
                        data['CARD NUMBER'] = line.split('TRACK 2 DATA:')[1].strip(' ')

                if 'CARD NUMBER' in line and 'CARD NUMBER' not in data:
                    data['CARD NUMBER'] = line.split(':')[1].strip(' ')

                if 'TRANSACTION NO' in line:
                    tranRrn = line.split(':', 1)[1].strip(' ')
                    data['UNIQUE TRAN NO'] = tranRrn.split("::")[0].strip(' ')
                    data['UNIQUE RRN NO'] = tranRrn.split("::")[1].strip(' ')
                # if 'RSP CODE' in line and 'TRANSACTION NO:'   in reqLines[index+1] and 'RS.' not  in line:
                #     if 'AMOUNT' in reqLines[index-7]:
                #             data['Amount'] = reqLines[index-7].split()[2].strip()
                #             status = reqLines[index+4]+reqLines[index+5]+reqLines[index+6]
                #             data['TRANSACTION_REMARKS'] = status
                #     elif 'AMOUNT' in reqLines[index-8]:
                #             data['Amount'] = reqLines[index-8].split()[2].strip()
                #             if 'CHECK'  in reqLines[index+3]:
                #                 data['TRANSACTION_REMARKS'] = reqLines[index+4]
                #
                if 'MINISTATEMENT' in line:
                    data['Tran Type'] = 'MINISTATEMENT'

                if 'PIN CHANGE' in line:
                    data['Tran Type'] = 'PIN CHANGE'

                if 'CASH TAKEN' in line:
                    cashTaken = True

                if 'TRANSACTION END' in line:
                    if data.get('RSP CODE', '') == '00' and data.get('Tran Type', '') == 'WITHDRAWAL':
                        if not cashTaken:
                            data['TRANSACTION_STATUS'] = 'ERROR FOUND'

                # if 'DISPENSER V4:' in line:
                #     print(line)
                # if 'ERROR' in line:
                #     print('*'*100)
                #     print(reqLines[index+1])
                #     print(reqLines[index-1])
                #     print(line)
                #     print('*' * 100)
            return data
        # currentFrame = pd.read_csv(fileName, delimiter=str(params.get("delimiter", ",")),
        #                                    skipfooter=int(params.get("skipfooter", 0)),
        #                                    skiprows=int(params.get("skiprows", 1)),
        #                                    usecols=list(feed_format.get('position')) or None,
        #                                    header=None, names=columnNames, converters=data_types, engine='python')
        #
        #         currentFrame['FEED_FILE_NAME'] = fileName.split('/')[-1]
        #         df = pd.concat([df, currentFrame], join_axes=[currentFrame.columns])
        #     except Exception, e:
        #         logger.info(fileName)
        #         logger.info(format_exc())
        #         logger.info("Unable to load the file " + fileName + ".\n"
        #                                                             "Please check that file is readable and is "
        #                                                             "as per the configured structure.\n"
        #                                                             "If problem persists contact Administrator.")
        #         raise ValueError("Unable to load the file " + fileName)
        #
        # if len(df) > 0:
        #     df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].applymap(lambda x: str(x).strip())
        #     df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].replace('nan', np.NaN)
        #
        #     for dateCols in dateColumns:
        #         dtpattern = dateCols["datePattern"]
        #         if dtpattern == '%d%m%Y':
        #             df[dateCols['fileColumn']] = df[dateCols['fileColumn']].astype(str)
        #             df['tdlen'] = pd.Series(df[dateCols['fileColumn']]).str.len()
        #             if list(df['tdlen'].unique()) != [8]:
        #                 df[dateCols['fileColumn']] = df.apply(
        #                     lambda x: '0' + x[dateCols['fileColumn']] if x['tdlen'] == 7 else x[
        #                         dateCols['fileColumn']], axis=1)
        #             del df['tdlen']
        #         df[dateCols['fileColumn']] = pd.to_datetime(df[dateCols['fileColumn']], format=dtpattern,
        #                                                     errors='raise')  # , errors='coerce'
        #
        #
        # logger.info('Total Records In CSV File : %s' % str(len(df)))
        # params['payload'][sourceName + '_' + 'rawData'] = df
        # return df