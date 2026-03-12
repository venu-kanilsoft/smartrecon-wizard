import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import pandas as pd
from mt940 import MT940
from . import FeedLoader
from traceback import format_exc


class SWIFTLoader(FeedLoader):
    def getType(self):
        return "Excel"

    def loadFile(self, fileNames, params={}):
        print(fileNames)
        df = pd.DataFrame()

        for fileName in fileNames:
            try:
                parsed = MT940(fileName)
                parsedDict = {}
                tranDict = {}
                swiftDf = pd.DataFrame()
                if len(parsed.statements) == 1:
                    print("IF ******")
                    statement = parsed.statements[0]
                    if 'account' in dir(statement):
                        acc = statement.account
                    if 'start_balance' in dir(statement):
                        if statement.start_balance:
                            startBalAmt = statement.start_balance.amount
                            startBalDate = statement.start_balance.date
                            startBalCurr = statement.start_balance.currency
                        else:
                            startBalAmt = 0
                            startBalDate = ''
                            startBalCurr = ''
                    if 'end_balance' in dir(statement):
                        if statement.end_balance:
                            endBalAmt = statement.end_balance.amount
                            endBalDate = statement.end_balance.date
                            endBalCurr = statement.end_balance.currency
                        else:
                            endBalAmt = 0
                            endBalDate = ''
                            endBalCurr = ''
                    for transaction in statement.transactions:
                        if 'date' not in tranDict.keys():
                            tranDict['date'] = []
                        tranDict['date'].append(transaction.date)
                        if 'booking' not in tranDict.keys():
                            tranDict['booking'] = []
                        tranDict['booking'].append(transaction.booking)
                        if 'amount' not in tranDict.keys():
                            tranDict['amount'] = []
                        tranDict['amount'].append(float(transaction.amount))
                        if 'id' not in tranDict.keys():
                            tranDict['id'] = []
                        tranDict['id'].append(transaction.id)
                        if 'reference' not in tranDict.keys():
                            tranDict['reference'] = []
                        tranDict['reference'].append(transaction.reference)
                        if 'institution_reference' not in tranDict.keys():
                            tranDict['institution_reference'] = []
                        tranDict['institution_reference'].append(transaction.institution_reference)
                        if 'additional_data' not in tranDict.keys():
                            tranDict['additional_data'] = []
                        tranDict['additional_data'].append(transaction.additional_data)
                        if 'description' not in tranDict.keys():
                            tranDict['description'] = []
                        tranDict['description'].append(transaction.description)
                    swiftDf = pd.DataFrame(tranDict)
                    swiftDf['startBalAmt'] = startBalAmt
                    swiftDf['startBalDate'] = startBalDate
                    swiftDf['startBalCurrency'] = startBalCurr
                    swiftDf['endBalAmt'] = endBalAmt
                    swiftDf['endBalDate'] = endBalDate
                    swiftDf['endBalCurrency'] = endBalCurr
                    swiftDf['account'] = acc
                    swiftDf['Dr/Cr'] = 'CR'
                    swiftDf.loc[swiftDf['amount'] < 0, 'Dr/Cr'] = 'DR'
                else:
                    print("ELSE ******")
                    for statement in parsed.statements:
                        tranDict = {}
                        stdf = pd.DataFrame()
                        if 'account' in dir(statement):
                            acc = statement.account
                        if 'start_balance' in dir(statement):
                            startBalAmt = statement.start_balance.amount
                            startBalDate = statement.start_balance.date
                            startBalCurr = statement.start_balance.currency
                        if 'end_balance' in dir(statement):
                            endBalAmt = statement.end_balance.amount
                            endBalDate = statement.end_balance.date
                            endBalCurr = statement.end_balance.currency

                        for transaction in statement.transactions:
                            if 'date' not in tranDict.keys():
                                tranDict['date'] = []
                            tranDict['date'].append(transaction.date)
                            if 'booking' not in tranDict.keys():
                                tranDict['booking'] = []
                            tranDict['booking'].append(transaction.booking)
                            if 'amount' not in tranDict.keys():
                                tranDict['amount'] = []
                            tranDict['amount'].append(float(transaction.amount))
                            if 'id' not in tranDict.keys():
                                tranDict['id'] = []
                            tranDict['id'].append(transaction.id)
                            if 'reference' not in tranDict.keys():
                                tranDict['reference'] = []
                            tranDict['reference'].append(transaction.reference)
                            if 'institution_reference' not in tranDict.keys():
                                tranDict['institution_reference'] = []
                            tranDict['institution_reference'].append(transaction.institution_reference)
                            if 'additional_data' not in tranDict.keys():
                                tranDict['additional_data'] = []
                            tranDict['additional_data'].append(transaction.additional_data)
                            if 'description' not in tranDict.keys():
                                tranDict['description'] = []
                            tranDict['description'].append(transaction.description)
                            if 'startBalAmt' not in tranDict.keys():
                                tranDict['startBalAmt'] = []
                            tranDict['startBalAmt'].append(float(startBalAmt))
                            if 'startBalDate' not in tranDict.keys():
                                tranDict['startBalDate'] = []
                            tranDict['startBalDate'].append(startBalDate)
                            if 'startBalCurrency' not in tranDict.keys():
                                tranDict['startBalCurrency'] = []
                            tranDict['startBalCurrency'].append(startBalCurr)
                            if 'endBalAmt' not in tranDict.keys():
                                tranDict['endBalAmt'] = []
                            tranDict['endBalAmt'].append(float(endBalAmt))
                            if 'endBalDate' not in tranDict.keys():
                                tranDict['endBalDate'] = []
                            tranDict['endBalDate'].append(endBalDate)
                            if 'endBalCurrency' not in tranDict.keys():
                                tranDict['endBalCurrency'] = []
                            tranDict['endBalCurrency'].append(endBalCurr)
                            if 'account' not in tranDict.keys():
                                tranDict['account'] = []
                            tranDict['account'].append(acc)
                        stdf = pd.DataFrame(tranDict)
                        swiftDf = swiftDf.append(stdf)

                swiftDf['startBalAmt'] = swiftDf['startBalAmt'].astype(int)
                swiftDf['endBalAmt'] = swiftDf['endBalAmt'].astype(int)

                swiftDf['date'] = swiftDf['date'].fillna('').apply(lambda x: x.strftime('%d-%m-%Y') if x else '')
                swiftDf['booking'] = swiftDf['booking'].fillna('').apply(lambda x: x.strftime('%d-%m-%Y') if x else '')
                swiftDf['startBalDate'] = swiftDf['startBalDate'].fillna('').apply(lambda x: x.strftime('%d-%m-%Y') if x else '')
                swiftDf['endBalDate'] = swiftDf['endBalDate'].fillna('').apply(lambda x: x.strftime('%d-%m-%Y') if x else '')

                swiftDf['Dr/Cr'] = 'CR'
                swiftDf.loc[swiftDf['amount'] < 0, 'Dr/Cr'] = 'DR'
                print("FILENAME:%s RECORDS:%s" % (fileName, len(swiftDf)))
                pd.set_option('display.max_columns', None)
                df = pd.concat([df, swiftDf])
                print(len(df))
            except Exception as e:
                print("EXCEPTION:%s" % e)
                print(e)

        if params.get('loadtype', '') == 'initial':
            print(df.to_csv("/tmp/df3.csv"))
            return True, df
        print(df.to_csv("/tmp/df3.csv"))

        return df
