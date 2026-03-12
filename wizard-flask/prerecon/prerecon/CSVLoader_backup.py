import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import os
import traceback
import numpy as np
import pandas as pd
from . import FeedLoader, FilterExecutor


class CSVLoader(FeedLoader):
    def __init__(self):
        self.params = {"feedformatFile": "", "delimiter": ",", "skipfooter": 0, "skiprows": 0}
        self.feedformatfilecolumns = ["Description", "DataType", "DatePattern"]

    def getType(self):
        return "CSV"

    def loadFile(self, fileNames, params={}):
        #print("IN CSV LOADER FILENAME:%s PARAMS:%s" % (fileNames, params))
        print("FILENAME:%s" % fileNames)
        if not bool(params):
            
            if os.path.exists(fileNames):
                print(fileNames)
                exit()
                currentFrame = pd.read_csv(fileNames[0], error_bad_lines=False, delimiter=',')
                currentFrame = currentFrame[0:500]
                if len(currentFrame) > 0:
                    return True, currentFrame
                else:
                    return False, 'File Is Empty'
            else:
                return False, 'File Does not exist in the specified Path'
        feed_format = params['feedformat']
        columnNames = feed_format['fileColumn'].tolist()
        dateColumns = feed_format[feed_format['dataType'] == 'np.datetime64'][['fileColumn', 'datePattern']].to_dict(
            orient='records')

        # force date-time columns as string (numeric date will inferred as floats if there are blanks in read_csv)
        feed_format['dataType'] = feed_format['dataType'].str.replace('np.datetime64', 'str')

        data_types = feed_format[feed_format['dataType'] != ''].set_index(feed_format['fileColumn'])[
            'dataType'].to_dict()
        data_types = {col: eval(dtype) for col, dtype in data_types.items()}

        # while loading carry forward records, check if any derived columns defined format accordingly
        data_types.update(params.get('derivedCols', {}))

        finaldf = pd.DataFrame(columns=columnNames)
        for fileName in fileNames:
            try:
                print("\nREAD CSV:%s %s %s %s %s %s %s" % (fileName, str(params.get("delimiter", ",")), int(params.get("skipfooter", 0)),
                                                            int(params.get("skiprows", 1)), list(feed_format.get('position')), columnNames, data_types))
                print("\n")
                print(params['payload'].keys())
            
                currentFrame = pd.read_csv(fileName, delimiter=str(params.get("delimiter", ",")),
                                           skipfooter=int(params.get("skipfooter", 0)),
                                           skiprows=int(params.get("skiprows", 1)),
                                           usecols=list(feed_format.get('position')) or None,
                                           header=None, names=columnNames, converters=data_types, engine='c', chunksize=50000, low_memory=False)

                newcurrentframe = pd.DataFrame()
                filters = params.get('filters', [])
                for cdf in currentFrame:
                    for expression in filters:
                        expression = expression.strip()
                        print("EXPRESSION:%s" % expression)
                        left = expression.split(' = ')[0]
                        expression = expression.split(' = ')[-1]
                        df = cdf
                        exec(left + '=' + expression + ';newdf=df')
                        cdf = locals()['newdf']
                    newcurrentframe = pd.concat([newcurrentframe, cdf])
                    print(len(newcurrentframe))

                newcurrentframe['FEED_FILE_NAME'] = fileName.split('/')[-1]
                finaldf = pd.concat([finaldf, newcurrentframe])

                #df = df.reindex(currentFrame.columns)
            except Exception as e:
                logger.info(fileName)
                logger.info(traceback.format_exc())
                logger.info("Unable to load the file " + fileName + ".\n"
                                                                    "Please check that file is readable and is "
                                                                    "as per the configured structure.\n"
                                                                    "If problem persists contact Administrator.")
                raise ValueError("Unable to load the file " + fileName)

        df = finaldf
        print("AFTER LOADING:%s" % len(df))
        if len(df) > 0:
            #df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].applymap(lambda x: str(x).strip())
            #df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].replace('nan', np.NaN)

            for dateCols in dateColumns:
                dtpattern = dateCols["datePattern"]
                if dtpattern == '%d%m%Y':
                    df[dateCols['fileColumn']] = df[dateCols['fileColumn']].astype(str)
                    df['tdlen'] = pd.Series(df[dateCols['fileColumn']]).str.len()
                    if list(df['tdlen'].unique()) != [8]:
                        df[dateCols['fileColumn']] = df.apply(
                            lambda x: '0' + x[dateCols['fileColumn']] if x['tdlen'] == 7 else x[
                                dateCols['fileColumn']], axis=1)
                    del df['tdlen']
                df[dateCols['fileColumn']] = pd.to_datetime(df[dateCols['fileColumn']], format=dtpattern,
                                                            errors='raise')  # , errors='coerce'


        print("TOTAL LOADED:%s" % len(df))
        #df.to_csv('/tmp/load.csv', index=False)
        logger.info('Total Records In CSV File : %s' % str(len(df)))
        return df
