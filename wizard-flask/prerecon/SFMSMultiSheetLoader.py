import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import sys
import xlrd
import pandas
import traceback
import numpy as np
import pandas as pd
from . import FeedLoader

class SFMSMultiSheetLoader(FeedLoader):

    def __init__(self):
        arams=None
    
    def getType(self):
        return "SFMSMultiSheetLoader"

    def rearrange_columns(self,arrangedf,listofcolumns):
        
        df1=pd.DataFrame()
        for col in listofcolumns:
            for cols in list(arrangedf.columns):
                if col == cols:
                    df1[cols] = arrangedf[cols]
        #taking all columns from df
        for colls in list(arrangedf.columns):
            if colls not in listofcolumns:
                df1[colls] = arrangedf[colls]

        return df1

    def loadFile(self, fileNames, params={}):

        for fileName in fileNames:
            xls=xlrd.open_workbook(fileName)
            sheets = xls.sheet_names()
            sheet=xls.sheet_by_index(0)

            if 'INWARD'==params['filetype']:

                head=params['headerkey'].split(',')
                print(head)
                params['headstart']=head[0]
                params['headend']=head[1]
                tail=params['footerkey'].split(',')
                params['tailstart']=tail[0]
                params['tailend']=tail[1]

                if params['headstart']:
                    dfskiprows=0
                    for rownum in range(sheet.nrows):
                        
                        if params['headstart'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            dfskiprows=rownum
                            break
                else:
                    return False, "HeaderKey not found"
                

                if not dfskiprows:
                    return False, "HeaderKey not found"

                if params['headend']:
                    df_skiprows=0
                    for rownum in range(sheet.nrows):
                        if params['headend'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df_skiprows=rownum
                else:
                    return False, "headerkey not found"
                

                if not df_skiprows:
                    return False, "headerkey not found"

                if params['tailstart']:
                    df1skiprows=0
                    for rownum in range(sheet.nrows):
                        if params['tailstart'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df1skiprows=rownum
                else:
                    return False, "tailkey not found"

                if not df1skiprows:
                    return False, "tailkey not found"


                if params['tailend']:
                    df1skipfooter=0
                    for rownum in range(sheet.nrows):
                        if params['tailend'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df1skipfooter=rownum+1
                else:
                    return False, "tailkey not found"
                

                if not df1skipfooter:
                    return False, "tailkey not found"

                df=pd.read_excel(fileName,skiprows=dfskiprows,skipfooter=df1skipfooter-df_skiprows)
                df1 = pd.read_excel(fileName,skiprows=df1skiprows,skipfooter=int(params['skipfooter']))
        

                if params['merge']=='true':
                    #if df1.empty:
                     #   return False, "REJECT Empty DataFrame"
                    #if df.empty:
                     #   return False, "CREDIT Empty DataFrame"
                    columns_arranged=self.rearrange_columns(listofcolumns=list(df.columns),arrangedf=df1)
                    return True,df.append(columns_arranged)
                
                elif params['typeoftransaction']=='CREDIT':
                    #if df.empty:
                     #   return False, "CREDIT Empty DataFrame"
                    return True,df

                elif params['typeoftransaction']=='REJECT':
                    #if df1.empty:
                     #   return False, "REJECT Empty DataFrame"
                    return True,df1
                else:
                    return False, 'Invalid Selection'
                return True, df

            elif 'OUTWARD'==params['filetype']:

                head=params['headerkey'].split(',')
                params['headstart']=head[0]
                params['headend']=head[1]
                tail=params['footerkey'].split(',')
                params['tailstart']=tail[0]
                params['tailend']=tail[1]

                if params['headstart']:
                    for rownum in range(sheet.nrows):
                        if params['headstart'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            dfskiprows=rownum
                            print('dfskiprows====='*100)
                            break
                else:
                    return False,"Header key not found"

                if not dfskiprows:
                    return False, "HeaderKey not found"

                if params['headend']:
                    df_skiprows=0
                    for rownum in range(sheet.nrows):
                        if params['headend'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df_skiprows=rownum
                            break
                else:
                    return False, "headerkey not found"

                if params['tailstart']:
                    for rownum in range(sheet.nrows):
                        if params['tailstart'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df1skiprows=rownum
                            print(df1skiprows)
                else:
                    return False, "tailkey not found"


                if not df1skiprows:
                    return False, "tailkey not found"

                if params['tailend']:
                    df1skipfooter=0
                    for rownum in range(sheet.nrows):
                        if params['tailend'] in ','.join([str(i) for i in sheet.row_values(rownum)]):
                            df1skipfooter=rownum+1
                else:
                    return False, "tailkey not found"

                if not df1skipfooter:
                    return False, "tailkey not found"
                print('akhil==='*200)
                print(df1skipfooter)
                print(df_skiprows)

                df=pd.read_excel(fileName,skiprows=dfskiprows,skipfooter=df1skipfooter-df_skiprows+int(params['skiprows']))
                  
                df1 = pd.read_excel(fileName,skiprows=df1skiprows,skipfooter=int(params['skipfooter']))
                
                if params['merge']=='true':
                    #if df1.empty:
                     #   return False, "REJECT Empty DataFrame"
                    #if df.empty:
                     #   return False, "CREDIT Empty DataFrame"
                    columns_arranged=self.rearrange_columns(listofcolumns=list(df.columns),arrangedf=df1)
                    return True,df.append(columns_arranged)

                elif params['typeoftransaction']=='CREDIT':
               #     if df.empty:
                #        return False, "CREDIT Empty DataFrame"
                    print('credit==============================')
                    print(df)
                    return True,df

                elif params['typeoftransaction']=='REJECT':
                 #   if df1.empty:
                  #      return False, "Empty DataFrame"
                    print('Reject======================')
                    print(df1.to_string())
                    return True,df1
                else:
                    return False, 'Invalid Selection'
                return True, df

