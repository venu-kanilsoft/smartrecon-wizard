import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import traceback
import numpy as np
import pandas as pd
from . import FeedLoader


class HTMLLoader(FeedLoader):
    def __init__(self):
        pass

    def getType(self):
        return "CSV"

    def loadFile(self, fileNames, params):
        df = None

        csvTypes = {}
        dateColumns = []
        columnNames = None

        if "feedformatFile" in params:
            feedformatfile = params["feedformatFile"]
            df = pd.read_csv(hashframe.config.get('mftpath') + "Reference/" + feedformatfile)

            requiredColumns = list()
            if 'Required' in df.columns:
                requiredColumns = df[df['Required'] == 'y']['Description'].tolist()

            if not 'useFileHeader' in params.keys():
                columnNames = df['Description'].tolist()

            for index, row in df.iterrows():
                if row.get('DataType', '') == 'np.datetime64':
                    dateColumns.append({"column": row['Description'], 'dtpatterns': row['DatePattern']})
                    continue
                if row.get('DataType', '') == 'np.int64':
                    continue
                csvTypes[row['Description']] = eval(row.get('DataType', 'str'))

        df = pd.DataFrame(columns=columnNames)
        for fileName in fileNames:
            try:
                df_list = pd.read_html(fileName, skiprows=params.get('skiprows', 0))
                currentFrame = pd.DataFrame(df_list[params.get('parseIndex', 0)])
                if columnNames:
                    currentFrame.columns = columnNames
                currentFrame['FEED_FILE_NAME'] = fileName.split('/')[-1]
                df = df.append(currentFrame, ignore_index=True)

            except Exception as e:
                logger.info(traceback.format_exc())
                logger.info("Unable to load the file " + fileName + ".\n"
                                                                    "Please check that file is readable and is "
                                                                    "as per the configured structure.\n"
                                                                    "If problem persists contact Administrator.")
                raise ValueError("Unable to load the file " + fileName)

        if len(df) > 0:
            df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].applymap(lambda x: str(x).strip())
            df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].replace('nan', np.NaN)

            for dateCols in dateColumns:
                dtpattern = dateCols["dtpatterns"]
                if dtpattern == '%d%m%Y':
                    df[dateCols['column']] = df[dateCols['column']].astype(str)
                    df['tdlen'] = pd.Series(df[dateCols['column']]).str.len()
                    if list(df['tdlen'].unique()) != [8]:
                        df[dateCols['column']] = df.apply(
                            lambda x: '0' + x[dateCols['column']] if x['tdlen'] == 7 else x[dateCols['column']], axis=1)
                    del df['tdlen']
                df[dateCols['column']] = pd.to_datetime(df[dateCols['column']], format=dtpattern,
                                                        errors='coerce')  # , errors='coerce'

        # discard non-mandatory columns
        if requiredColumns:
            df = df[requiredColumns]

        logger.info('Total Records In HTML File : %s' % str(len(df)))
        return df
