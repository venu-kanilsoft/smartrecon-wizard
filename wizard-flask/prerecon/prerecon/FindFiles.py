import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")

import os
import re
import datetime


class FindFiles:
    def __init__(self, stmtDate):
        self.stmtDate = stmtDate

    # Set raiseError = False to ignore errors incase if files not found.
    def findFiles(self, feedPath, fpattern, delta=0, raiseError=True):
        if '#' in fpattern:
            indx1 = fpattern.index('#')
            indx2 = fpattern.index('#', indx1 + 1)
            dpattern = fpattern[indx1 + 1:indx2]
            dstr = (self.stmtDate - datetime.timedelta(delta)).strftime(dpattern)
            fpattern = fpattern.replace('#' + dpattern + '#', dstr)
        else:
            pass
            # raise BaseException("Invalid file pattern %s" % fpattern)
        if not os.path.exists(feedPath):
            raise Exception('Feed Path %s Does not exits' % feedPath)
        print("FEEDPATH:%s PATTERN:%s" % (feedPath, fpattern))
        files = [feedPath + "/" + f for f in os.listdir(feedPath) if re.match(fpattern.lower(), f.lower())]

        logger.info('-------------------------------------------------')
        logger.info('Files found with pattern %s : %s' % (fpattern, len(files)))

        print("FEEDPATH:%s" % feedPath)
        if len(files) == 0 and raiseError:
            logger.info('-------------------------------------------------')
            logger.info("Feed file with pattern %s not received" % fpattern)
            print("Feed file with pattern %s not received" % fpattern)
            raise Exception("Could not find feed file with pattern %s" % fpattern)

        return files
