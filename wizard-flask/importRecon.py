import hashframe
import os
import sys
import bson
import json
import string
import random
import shutil
import pyminizip


class ReconsElastic(hashframe.ElasticCollection):
    def __init__(self, indexName=None):
        schema = hashframe.config.get("database/db/recons")
        super(ReconsElastic, self).__init__(indexName=indexName, schema=schema, purge_unknown=True, applyAcls=False)


def importReconDetails(zipfilepath):
    letters = string.ascii_lowercase
    result_str = ''.join(random.choice(letters) for i in range(8))
    extractpath = '/tmp/%s' % result_str

    os.makedirs(extractpath)
    # uncompress the file
    try:
        pyminizip.uncompress(zipfilepath, 'password', extractpath, 0)
    except Exception as e:
        print(e)
        shutil.rmtree(extractpath)
        return "Unable to extract file please upload correct file"

    if not os.path.exists(extractpath):
        shutil.rmtree(extractpath)
        return 'File extract failed'

    # get recon id
    f = open(extractpath + '/recons.json')
    recondata = f.read()
    f.close()
    recondata = json.loads(recondata)
    recondata['_id'] = recondata['_id']['$oid']
    if 'currentStmtDate' in recondata:
        del recondata['currentStmtDate']
    if 'prevStmtDate' in recondata:
        del recondata['prevStmtDate']
    recon_id = recondata['reconId']

    # importing data from files into db
    cmdlist = []
    db_name = hashframe.config.get('dbName')
    cmdlist.append('mongoimport -d %s -c recons --mode=upsert %s/recons.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c sourceReference --mode=upsert %s/sourcereference.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c matchRuleSumColumns --mode=upsert %s/matchrulesumcol.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c matchRuleReference --mode=upsert %s/matchruleref.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c flows --mode=upsert %s/flows.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c feeddata --mode=upsert %s/feeddata.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c automailer --mode=upsert %s/automailer.json' % (db_name, extractpath))
    cmdlist.append('mongoimport -d %s -c report_data --mode=upsert %s/report_data.json' % (db_name, extractpath))

    fileslist = os.listdir(extractpath)
    for fl in fileslist:
        flobj = fl.replace('.json', '')
        if bson.objectid.ObjectId.is_valid(flobj):
            cmdlist.append('mongoimport -d %s -c source_data --mode=upsert %s/%s' % (db_name, extractpath, fl))

    for cmd in cmdlist:
        hashframe.execute(cmd)

    # inserting recon data into elastic
    recons = ReconsElastic(db_name)
    doc = {'family.keyword': 'recons', "species.keyword": "recons", "reconId.keyword": recon_id}
    query = {"query": {"bool": {"must": [{"match": {key: value}} for key, value in doc.items()]}}}
    status, data = recons.get_all(query)
    if status and data['data']:
        recons.modify(data['data'][0]['_id'], recondata)
    else:
        recons.create(recondata)

    shutil.rmtree(extractpath)
    return "Recon imported"


if __name__ == '__main__':
    arglen = len(sys.argv)
    if arglen == 2:
        print(importReconDetails(sys.argv[1]))
    else:
        print('USAGE:')
        print('   python importRecon.py <ZIP_FILE_PATH>')

