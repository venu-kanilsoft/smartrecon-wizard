import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")
import os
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
        df = pd.DataFrame()
        csvTypes = {}
        dateColumns = []
        columnNames = None
        if params['structureid']:
            filepath = os.path.join(hashframe.config.get('mftpath'),'structureFile',params['structureid'],params['structureFileName'])
            if os.path.exists(filepath):
                feed_format = pd.read_csv(filepath)
                dateColumns = feed_format[feed_format['dataType'] == 'np.datetime64'][['fileColumn', 'datePattern']].to_dict(
                    orient='records')

                # force date-time columns as string (numeric date will infered as floats if there are blanks in read_csv)
                feed_format['dataType'] = feed_format['dataType'].str.replace('np.datetime64', 'str')

                data_types = feed_format[feed_format['dataType'] != ''].set_index(feed_format['fileColumn'])['dataType'].to_dict()
                data_types = {col: eval(dtype) for col, dtype in data_types.items()}

                col_names = feed_format['fileColumn'].tolist()
                df = pd.DataFrame(columns=col_names)

            for fileName in fileNames:
                HTMLdf = pd.DataFrame()
                if os.path.exists(fileName):
                    try:
                        df_list = pd.read_html(fileName, skiprows=params.get('skiprows', 0))
                        for index in params.get('parseIndex', []):
                            currentFrame = pd.DataFrame(df_list[index])
                            if col_names:
                                currentFrame.columns = col_names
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

            logger.info('Total Records In HTML File : %s' % str(len(df)))
            return True,df
        else:
                raise "Structure File is not there."  
