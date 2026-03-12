import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import pandas as pd
import  numpy as np
from . import FeedLoader
import re
import traceback
# from traceback import format_exc

class FXRLoader(FeedLoader):
    def getType(self):
        return "Excel"
    
    def loadFile(self, fileNames, params={}):
        logger.info("FXR loading files:%s" % fileNames)
        dfmaster=pd.DataFrame()
        final_df = pd.DataFrame()
        for fileName in fileNames:
            try:
                with open(fileName, 'r') as f:
                    lines = f.read().splitlines()
                    count=''
                    count1=''
                    vostro=''
                    for line in lines:
                        print(line)
                        if 'Vostro Name' in line:
                            vostro=re.split("\s{3,}", line)[1].split(':')[1]
                        if 'BSP Production' in line:
                            count=0
                        if 'Entry Type' in line:
                            count=1
                        if 'Opening Balance' in line:
                            count1=1
                        if 'Accrued Interest'in line:
                            count1 = 0
                        if count==1 and count1==1:
                            df=pd.DataFrame(columns=['Entry Type','Cash Date','Trasaction No','Cash In','Cash Out','vostro Name','Opening Balance','Closing Balance'])
                            line1=re.split("\s{3,}", line)
                            print(line1)
                            # if len(line.replace(' ', 'pra').rstrip('pra').split('pra'))>88:
                            #     cashout=''
                            # else:
                            #     cashin=''
                            if len(line1)==3:
                                df['Entry Type']=df['Entry Type'].append(pd.Series(0))
                                df['Cash Date']='0'
                                df['Trasaction No']='0'
                                df['Cash In']='0'
                                if 'Opening Balance' in line:
                                    df['Entry Type']='Opening Balance'
                                    df['Opening Balance']=line1[1]
                                    df['Closing Balance']='0'
                                else:
                                    df['Closing Balance'] = line1[1]
                                    df['Opening Balance']='0'
                                    df['Entry Type'] ='Closing Balance'
                                df['Cash Out']='0'
                                df['vostro Name']=vostro
                                dfmaster=dfmaster.append(df)
                            if len(line1)>3:
                                if len(line1)==4:
                                    df['Entry Type']=df['Entry Type'].append(pd.Series(line1[0]))
                                    df['Cash Date']=line1[1].split()[0]
                                    df['Trasaction No']=line1[1].split()[1]
                                    if len(line.replace(' ', 'pra').rstrip('pra').split('pra')) > 88:
                                        df['Cash Out'] = line1[2]
                                    else:
                                        df['Cash In']=line1[2]
                                    # df['Cash In']=line1[1].split()[-1]
                                    # df['Cash Out'] = line1[2]
                                    df['vostro Name'] = vostro
                                    dfmaster = dfmaster.append(df)

                                if len(line1)==5:
                                    df['Entry Type']=df['Entry Type'].append(pd.Series(line1[0]+line1[1]))
                                    df['Cash Date']=line1[2].split()[0]
                                    df['Trasaction No']=line1[2].split()[1]
                                    if len(line.replace(' ', 'pra').rstrip('pra').split('pra')) > 88:
                                        df['Cash Out'] = line1[-2]
                                    else:
                                        df['Cash In']=line1[-2]
                                    # df['Cash In']=line1[2].split()[-1]
                                    # df['Cash Out'] = line1[-2]
                                    df['vostro Name'] = vostro
                                    dfmaster = dfmaster.append(df)
                final_df = final_df.append([dfmaster])
            except Exception as e:
                logger.info(fileName)
                logger.info(traceback.format_exc())
                logger.info("Unable to load the file " + fileName + ".\n"
                                                                    "Please check that file is readable and is "
                                                                    "as per the configured structure.\n"
                                                                    "If problem persists contact Administrator.")
                raise ValueError("Unable to load the file " + fileName)
        final_df[['Cash In','Closing Balance','Cash Out']]=final_df[['Cash In','Closing Balance','Cash Out']].fillna('0')
        final_df=final_df[~final_df['Cash In'].str.contains('_|BO|Report')].reset_index(drop=True)
        final_df=final_df[~final_df['Closing Balance'].str.contains('_|BO|Report')].reset_index(drop=True)
        final_df=final_df[~final_df['Cash Out'].str.contains('Copyright')].reset_index(drop=True)
        print(final_df)
        return True, final_df