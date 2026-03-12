import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")
import os
import traceback
import numpy as np
import pandas as pd
from . import FeedLoader
import tabula

class PDFLoader(FeedLoader):
    def getType(self):
        return "PDF"

    def loadFile(self, fileNames, params={}):
        df = pd.DataFrame()
        logger.info("PDFLoader loading files:%s" % fileNames)
        for eachFile in fileNames:
            fileDf = pd.DataFrame()
            tables = tabula.read_pdf(eachFile,pages=1,multiple_tables=True)
            for table in tables:
                    fileDf = fileDf.append(pd.DataFrame(table))
            df = df.append(fileDf)
        logger.info('Total Records In CSV File : %s' % str(len(df)))
        df.to_csv("/tmp/pdf.csv")
        return df
