import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import subprocess
from . import FeedLoader


class MasterCardIPMLoader(FeedLoader):
    def __init__(self):
        self.params = {}
        self.flFactory = FeedLoader.FeedLoaderFactory()
        self.csvloader=self.flFactory.getInstance("CSV")

    def loadFile(self, fileNames, params):
        csvfiles=[]
        for fileName in fileNames:
            output = subprocess.check_output(['mideu', 'extract',"-s","ascii",fileName])
            csvfiles.append(fileName+".csv")
        return self.csvloader.loadFile(csvfiles,params)

