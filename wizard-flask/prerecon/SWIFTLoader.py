import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import pandas as pd
from mt940 import MT940
from . import FeedLoader
import datetime
from traceback import format_exc

class SWIFTLoader():
    def getType(self):
        return "Excel"

    def loadFile(self, fileNames, params={}):
        df = pd.DataFrame()
        swiftDf = pd.DataFrame()
        for fileName in fileNames:
            leng = 0
            try:
                parsed = MT940(fileName)
                tranDict = {}
                if len(parsed.statements) == 1:
                    print("IF ******")
                    statement = parsed.statements[0]
                    print(statement)
                    print(fileName)
                    if 'account' in dir(statement):
                        acc = statement.account
                    else:
                        acc = ''
                    if 'statement' in dir(statement):
                        sat = statement.statement
                    else:
                        sat = ''
                    if 'information' in dir(statement):
                        inf = statement.information
                    else:
                        inf = ''
                    if 'start_balance' in dir(statement):
                        if statement.start_balance:
                            if statement.start_balance.amount:
                                startBalAmt = statement.start_balance.amount
                            else:
                                startBalAmt = 0
                            if statement.start_balance.date:
                                startBalDate = statement.start_balance.date
                            else:
                                startBalDate = ''
                            if statement.start_balance.currency:
                                startBalCurr = statement.start_balance.currency
                            else:
                                startBalCurr = ''
                        else:
                            startBalAmt = 0
                            startBalDate = ''
                            startBalCurr = ''
                    print(startBalAmt,startBalDate,startBalCurr)
                    if 'intermidiate_start_balance' in dir(statement):
                        if statement.intermidiate_start_balance:
                            if statement.intermidiate_start_balance.amount:
                                intermidiatestartBalAmt = statement.intermidiate_start_balance.amount
                            else:
                                intermidiatestartBalAmt = 0
                            if statement.intermidiate_start_balance.date:
                                intermidiatestartBalDate = statement.intermidiate_start_balance.date
                            else:
                                intermidiatestartBalDate = ''
                            if statement.intermidiate_start_balance.currency:
                                intermidiatestartBalCurr = statement.intermidiate_start_balance.currency
                            else:
                                intermidiatestartBalCurr = ''
                        else:
                            intermidiatestartBalAmt = 0
                            intermidiatestartBalDate = ''
                            intermidiatestartBalCurr = ''
                    else:
                        intermidiatestartBalAmt = 0
                        intermidiatestartBalDate = ''
                        intermidiatestartBalCurr = ''
                    if 'intermidiate_end_balance' in dir(statement):
                        if statement.intermidiate_end_balance:
                            if statement.intermidiate_end_balance.amount:
                                intermidiateendBalAmt = statement.intermidiate_end_balance.amount
                            else:
                                intermidiateendBalAmt = 0
                            if statement.intermidiate_end_balance.date:
                                intermidiateendBalDate = statement.intermidiate_end_balance.date
                            else:
                                intermidiateendBalDate = ''
                            if statement.intermidiate_end_balance.currency:
                                intermidiateendBalCurr = statement.intermidiate_end_balance.currency
                            else:
                                intermidiateendBalCurr = ''
                        else:
                            intermidiateendBalAmt = 0
                            intermidiateendBalDate = ''
                            intermidiateendBalCurr = ''
                    else:
                        intermidiateendBalAmt = 0
                        intermidiateendBalDate = ''
                        intermidiateendBalCurr = ''
                    if 'end_balance' in dir(statement):
                        if statement.end_balance:
                            if statement.end_balance.amount:
                                endBalAmt = statement.end_balance.amount
                            else:
                                endBalAmt = 0
                            if statement.end_balance.date:
                                endBalDate = statement.end_balance.date
                            else:
                                endBalDate = ''
                            if statement.end_balance.currency:
                                endBalCurr = statement.end_balance.currency
                            else:
                                endBalCurr = ''
                        else:
                            endBalAmt = 0
                            endBalDate = ''
                            endBalCurr = ''
                    else:
                        endBalAmt = 0
                        endBalDate = ''
                        endBalCurr = ''
                    if len(statement.transactions) > 0:
                        for transaction in statement.transactions:
                            if transaction:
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
                                if 'statement' not in tranDict.keys():
                                    tranDict['statement'] = []
                                tranDict['statement'].append(sat)
                                if 'information' not in tranDict.keys():
                                    tranDict['information'] = []
                                tranDict['information'].append(inf)
                    else:
                        tranDict['date'] = []
                        tranDict['booking'] = []
                        tranDict['amount'] = []
                        tranDict['id'] = []
                        tranDict['reference'] = []
                        tranDict['institution_reference'] = []
                        tranDict['additional_data'] = []
                        tranDict['description'] = []
                        tranDict['statement'] = []
                        tranDict['information'] = []
                        tranDict['date'].append('')
                        tranDict['booking'].append('')
                        tranDict['amount'].append(0)
                        tranDict['id'].append('')
                        tranDict['reference'].append('')
                        tranDict['institution_reference'].append('')
                        tranDict['additional_data'].append('')
                        tranDict['description'].append('')
                        tranDict['statement'].append(sat)
                        tranDict['information'].append(inf)
                    
                    swiftDf = pd.DataFrame(tranDict)
                    if not swiftDf.empty:
                        swiftDf['startBalAmt'] = startBalAmt
                        swiftDf['startBalDate'] = startBalDate
                        swiftDf['startBalCurrency'] = startBalCurr
                        swiftDf['intermidiatestartBalAmt'] = intermidiatestartBalAmt
                        swiftDf['intermidiatestartBalDate'] = intermidiatestartBalDate
                        swiftDf['intermidiatestartBalCurr'] = intermidiatestartBalCurr
                        swiftDf['intermidiateendBalAmt'] = intermidiateendBalAmt
                        swiftDf['intermidiateendBalDate'] = intermidiateendBalDate
                        swiftDf['intermidiateendBalCurr'] = intermidiateendBalCurr
                        swiftDf['endBalAmt'] = endBalAmt
                        swiftDf['endBalDate'] = endBalDate
                        swiftDf['endBalCurrency'] = endBalCurr
                        swiftDf['account'] = acc
                        swiftDf['statement'] = sat
                        swiftDf['information'] = inf
                        swiftDf['Dr/Cr'] = 'C'
                        if 'amount' in swiftDf:
                            swiftDf[['amount']] = swiftDf[['amount']].fillna(value=0)
                            swiftDf.loc[swiftDf['amount'] < 0, 'Dr/Cr'] = 'D'
                        leng += swiftDf.shape[0]
                        print('#' * 50)
                        print(leng)
                        print('#' * 50)
                        endBalAmt = 0
                        endBalCurr = ''
                        endBalDate = ''
                else:
                    print("ELSE ******")
                    print(fileName)
                    for statement in parsed.statements:
                        tranDict = {}
                        if 'account' in dir(statement):
                            acc = statement.account
                        if 'statement' in dir(statement):
                            sat = statement.statement
                        if 'information' in dir(statement):
                            inf = statement.information
                        if 'start_balance' in dir(statement):
                            if statement.start_balance:
                                if statement.start_balance.amount:
                                    startBalAmt = statement.start_balance.amount
                                else:
                                    startBalAmt = 0
                                if statement.start_balance.date:
                                    startBalDate = statement.start_balance.date
                                else:
                                    startBalDate = ''
                                if statement.start_balance.currency:
                                    startBalCurr = statement.start_balance.currency
                                else:
                                    startBalCurr = ''
                            else:
                                startBalAmt = 0
                                startBalDate = ''
                                startBalCurr = ''
                        if 'intermidiate_start_balance' in dir(statement):
                            if statement.intermidiate_start_balance:
                                if statement.intermidiate_start_balance.amount:
                                    intermidiatestartBalAmt = statement.intermidiate_start_balance.amount
                                else:
                                    intermidiatestartBalAmt = 0
                                if statement.intermidiate_start_balance.date:
                                    intermidiatestartBalDate = statement.intermidiate_start_balance.date
                                else:
                                    intermidiatestartBalDate = ''
                                if statement.intermidiate_start_balance.currency:
                                    intermidiatestartBalCurr = statement.intermidiate_start_balance.currency
                                else:
                                    intermidiatestartBalCurr = ''
                            else:
                                intermidiatestartBalAmt = 0
                                intermidiatestartBalDate = ''
                                intermidiatestartBalCurr = ''
                        else:
                            intermidiatestartBalAmt = 0
                            intermidiatestartBalDate = ''
                            intermidiatestartBalCurr = ''
                        if 'intermidiate_end_balance' in dir(statement):
                            if statement.intermidiate_end_balance:
                                if statement.intermidiate_end_balance.amount:
                                    intermidiateendBalAmt = statement.intermidiate_end_balance.amount
                                else:
                                    intermidiateendBalAmt = 0
                                if statement.intermidiate_end_balance.date:
                                    intermidiateendBalDate = statement.intermidiate_end_balance.date
                                else:
                                    intermidiateendBalDate = ''
                                if statement.intermidiate_end_balance.currency:
                                    intermidiateendBalCurr = statement.intermidiate_end_balance.currency
                                else:
                                    intermidiateendBalCurr = ''
                            else:
                                intermidiateendBalAmt = 0
                                intermidiateendBalDate = ''
                                intermidiateendBalCurr = ''
                        else:
                            intermidiateendBalAmt = 0
                            intermidiateendBalDate = ''
                            intermidiateendBalCurr = ''

                        if 'end_balance' in dir(statement):
                            if statement.end_balance:
                                if statement.end_balance.amount:
                                    endBalAmt = statement.end_balance.amount
                                else:
                                    endBalAmt = 0
                                if statement.end_balance.date:
                                    endBalDate = statement.end_balance.date
                                else:
                                    endBalDate = ''
                                if statement.end_balance.currency:
                                    endBalCurr = statement.end_balance.currency
                                else:
                                    endBalCurr = ''
                            # else:
                            #     endBalAmt = 0
                            #     endBalDate = ''
                            #     endBalCurr = ''
                            else:
                                endBalAmt = 0
                                endBalDate = ''
                                endBalCurr = ''
                        if len(statement.transactions) > 0:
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
                                if 'intermidiatestartBalAmt' not in tranDict.keys():
                                    tranDict['intermidiatestartBalAmt'] =[]
                                tranDict['intermidiatestartBalAmt'].append(intermidiatestartBalAmt)
                                if 'intermidiatestartBalDate' not in tranDict.keys():
                                    tranDict['intermidiatestartBalDate'] =[]
                                tranDict['intermidiatestartBalDate'].append(intermidiatestartBalDate)
                                if 'intermidiatestartBalCurr' not in tranDict.keys():
                                    tranDict['intermidiatestartBalCurr'] =[]
                                tranDict['intermidiatestartBalCurr'].append(intermidiatestartBalCurr)
                                if 'intermidiateendBalAmt' not in tranDict.keys():
                                    tranDict['intermidiateendBalAmt'] =[]
                                tranDict['intermidiateendBalAmt'].append(intermidiateendBalAmt)
                                if 'intermidiateendBalDate' not in tranDict.keys():
                                    tranDict['intermidiateendBalDate'] =[]
                                tranDict['intermidiateendBalDate'].append(intermidiateendBalDate)
                                if 'intermidiateendBalCurr' not in tranDict.keys():
                                    tranDict['intermidiateendBalCurr'] =[]
                                tranDict['intermidiateendBalCurr'].append(intermidiateendBalCurr)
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
                                if 'statement' not in tranDict.keys():
                                    tranDict['statement'] = []
                                tranDict['statement'].append(sat)
                                if 'information' not in tranDict.keys():
                                    tranDict['information'] = []
                                tranDict['information'].append(inf)
                            stdf = pd.DataFrame(tranDict)
                            swiftDf = swiftDf.append(stdf)
                        else:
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
                            if 'intermidiatestartBalAmt' not in tranDict.keys():
                                tranDict['intermidiatestartBalAmt'] =[]
                            tranDict['intermidiatestartBalAmt'].append(intermidiatestartBalAmt)
                            if 'intermidiatestartBalDate' not in tranDict.keys():
                                tranDict['intermidiatestartBalDate'] =[]
                            tranDict['intermidiatestartBalDate'].append(intermidiatestartBalDate)
                            if 'intermidiatestartBalCurr' not in tranDict.keys():
                                tranDict['intermidiatestartBalCurr'] =[]
                            tranDict['intermidiatestartBalCurr'].append(intermidiatestartBalCurr)
                            if 'intermidiateendBalAmt' not in tranDict.keys():
                                tranDict['intermidiateendBalAmt'] =[]
                            tranDict['intermidiateendBalAmt'].append(intermidiateendBalAmt)
                            if 'intermidiateendBalDate' not in tranDict.keys():
                                tranDict['intermidiateendBalDate'] =[]
                            tranDict['intermidiateendBalDate'].append(intermidiateendBalDate)
                            if 'intermidiateendBalCurr' not in tranDict.keys():
                                tranDict['intermidiateendBalCurr'] =[]
                            tranDict['intermidiateendBalCurr'].append(intermidiateendBalCurr)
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
                            if 'statement' not in tranDict.keys():
                                tranDict['statement'] = []
                            tranDict['statement'].append(sat)
                            if 'information' not in tranDict.keys():
                                tranDict['information'] = []
                            tranDict['information'].append(inf)
                        stdf = pd.DataFrame(tranDict)
                        swiftDf = swiftDf.append(stdf)
                if not swiftDf.empty:
                    swiftDf['FEED_FILE_NAME'] = fileName.split('/')[-1]
                    swiftDf['Dr/Cr'] = 'C'
                    if 'amount' in swiftDf:
                        swiftDf[['amount']] = swiftDf[['amount']].fillna(value=0)
                        swiftDf.loc[swiftDf['amount'] < 0, 'Dr/Cr'] = 'D'
                    print("FILENAME:%s RECORDS:%s" % (fileName, len(swiftDf)))
                    pd.set_option('display.max_columns', None)
                    df = pd.concat([df, swiftDf])
                    print('totaldataframe',len(df))
            except Exception as e:
                print("EXCEPTION:%s" % e)
                print('ErrorFile',fileName)
                print(e)
        if params.get('loadtype', '') == 'initial':
        #    df.rename(columns={"date": "Value Date", "booking": "Entry Date", "amount": "Amount", "id": "Transaction Id",
        #                    "reference": "Transation Reference",
        #                    "institution_reference": "Institution Reference", "additional_data": "Custumer Reference",
        #                    "description": "Description",
        #                    "statement": "Bank Transaction Reference", "startBalAmt": "Opening Balance",
        #                    "startBalDate": "Opening Balance Date","intermidiatestartBalAmt":"Intermidiate start Balance",
        #                    "intermidiatestartBalDate":"intermidiate Balance Date","intermidiatestartBalCurr":"intermidiate Balance Currency",
        #                    "intermidiateendBalAmt":"intermidiate End Balance","intermidiateendBalDate":"intermidiate End Date","intermidiateendBalCurr":"intermidiate End Currency",
        #                    "startBalCurrency": "Opening Balance Currency", "endBalAmt": "Closing Balance",
        #                    "endBalDate": "Closing Balance Date","information":"Information",
        #                    "endBalCurrency": "Closing Balance Currency", "account": "Nostro Account",
        #                    "Dr/Cr": "Currency Dr/Cr"}, inplace=True)
           df['account']=df['account'].str.lstrip('0')
           return True, df
        # df.rename(columns={"date": "Value Date", "booking": "Entry Date", "amount": "Amount", "id": "Transaction Id",
        #                    "reference": "Transation Reference",
        #                    "institution_reference": "Institution Reference", "additional_data": "Custumer Reference",
        #                    "description": "Description",
        #                    "statement": "Bank Transaction Reference", "startBalAmt": "Opening Balance",
        #                    "startBalDate": "Opening Balance Date","intermidiatestartBalAmt":"Intermidiate start Balance",
        #                    "intermidiatestartBalDate":"intermidiate Balance Date","intermidiatestartBalCurr":"intermidiate Balance Currency",
        #                    "intermidiateendBalAmt":"intermidiate End Balance","intermidiateendBalDate":"intermidiate End Date","intermidiateendBalCurr":"intermidiate End Currency",
        #                    "startBalCurrency": "Opening Balance Currency", "endBalAmt": "Closing Balance",
        #                    "endBalDate": "Closing Balance Date","information":"Information",
        #                    "endBalCurrency": "Closing Balance Currency", "account": "Nostro Account",
        #                    "Dr/Cr": "Currency Dr/Cr"}, inplace=True)
        df = df.drop_duplicates(subset=['statement','accountt','amount','reference','institution_reference'])
        return True, df
