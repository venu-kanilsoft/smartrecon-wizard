import hashframe
logr = hashframe.logger.Logger.getInstance("smartrecon")

import sys
import pymongo
import FlowElements

mongohost = hashframe.config.get('mongoHost')
dbName = hashframe.config.get('dbName')


def flowRunner(stmtDate, reconId, file=""):
    flows = pymongo.MongoClient(mongohost)[dbName]['flows'].find_one({'reconId': reconId})
    nodes = flows.get('nodes', [])
    reconName = flows.get('reconName', '')
    logr.info("Starting flow for:%s" % reconName)
    if len(nodes):
        initializer = nodes[0]
        initializer['properties']['reconId'] = reconId
        initializer['properties']['reconName'] = reconName
        initializer['properties']['statementDate'] = stmtDate
        initializer['properties']['basePath'] = hashframe.config.get('mftpath')
        # initializer['properties']['uploadFileName'] = file
        # initializer['properties']['compressionType'] = '.zip'

        nodes[0] = initializer
        FlowElements.FlowRunner(nodes).run()


if __name__ == "__main__":
    reconId = sys.argv[1]
    statementDate = sys.argv[2]
    #file = sys.argv[3]
    flowRunner(statementDate, reconId)

