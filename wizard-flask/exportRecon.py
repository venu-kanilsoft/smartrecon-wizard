import hashframe
import os
import sys
import bson
import flask
import string
import random
import shutil
import pyminizip
from bson import json_util
from pymongo import MongoClient


class ReconExport(object):
    def get_random_string(self, length):
        letters = string.ascii_lowercase
        result_str = ''.join(random.choice(letters) for i in range(length))
        return result_str

    def _write_dump(self, cursor, filepath):
        """Write cursor documents to a JSON file as a list of dictionaries."""
        docs = list(cursor)
        with open(filepath, 'w') as f:
            f.write(json_util.dumps(docs))

    def _exportrecon(self, recon_id, path=''):
        db_name = hashframe.config.get('dbName')
        mongo_client = MongoClient(hashframe.config.get('mongoHost'))
        print("Recon ID:", recon_id)
        print("DB NAME:", db_name)
        db_name = "smartrecon"
        mongo_db = mongo_client[db_name]

        # UI passes recon._id (MongoDB ObjectId); collections use string reconId. Resolve to string reconId.
        effective_recon_id = recon_id
        if recon_id and bson.objectid.ObjectId.is_valid(str(recon_id)):
            recon_doc = mongo_db['recons'].find_one({'_id': bson.ObjectId(recon_id)})
            if recon_doc and recon_doc.get('reconId'):
                effective_recon_id = recon_doc['reconId']
        recon_id = effective_recon_id

        if not path:
            path = '/tmp/%s' % self.get_random_string(8)
            os.makedirs(path)
        zipfp = os.path.join(path, recon_id + '.zip')

        # recons
        self._write_dump(
            mongo_db['recons'].find({'reconId': recon_id}),
            os.path.join(path, 'recons.json'))

        # sourceReference
        self._write_dump(
            mongo_db['sourceReference'].find({'reconId': recon_id}),
            os.path.join(path, 'sourcereference.json'))

        # source_data (per source)
        recon_data = mongo_db['recons'].find_one({'reconId': recon_id})
        if not recon_data:
            raise ValueError("Recon not found for reconId=%s" % recon_id)
        reconsources = recon_data.get('sources', [])
        for srcid in reconsources:
            srcdata = mongo_db['sourceReference'].find_one({'_id': bson.ObjectId(srcid)})
            if not srcdata:
                continue
            sid = srcdata.get('sourceId', '')
            if bson.objectid.ObjectId.is_valid(sid):
                self._write_dump(
                    mongo_db['source_data'].find({'_id': bson.ObjectId(sid)}),
                    os.path.join(path, '%s.json' % sid))

        # matchRuleSumColumns
        self._write_dump(
            mongo_db['matchRuleSumColumns'].find({'reconId': recon_id}),
            os.path.join(path, 'matchrulesumcol.json'))

        # matchRuleReference
        self._write_dump(
            mongo_db['matchRuleReference'].find({'reconId': recon_id}),
            os.path.join(path, 'matchruleref.json'))

        # flows
        self._write_dump(
            mongo_db['flows'].find({'reconId': recon_id}),
            os.path.join(path, 'flows.json'))

        # feeddata
        self._write_dump(
            mongo_db['feeddata'].find({'reconId': recon_id}),
            os.path.join(path, 'feeddata.json'))

        # automailer
        self._write_dump(
            mongo_db['automailer'].find({'RECON_ID': recon_id}),
            os.path.join(path, 'automailer.json'))

        # report_data
        self._write_dump(
            mongo_db['report_data'].find({'reconId': recon_id}),
            os.path.join(path, 'report_data.json'))

        compression_level = 9  # 1-9
        os.chdir(path)
        pyminizip.compress_multiple(os.listdir(path), [], zipfp, "password", compression_level)
        print("Final File:%s" % zipfp)
        return zipfp

    def exportrecon(self, recon_id, path=''):
        zipfp = self._exportrecon(recon_id, path)

        userid = flask.session["sessionData"]["userId"]
        zippath = '/data/ngerecon/wizard/wizard-ui/files/Outputs/' + userid
        if not os.path.exists(zippath):
            os.makedirs(zippath)
        shutil.copy(zipfp, zippath)

        # Delete the folder
        shutil.rmtree('/'.join(zipfp.split('/')[0:-1]))

        return True, os.path.join('files', 'Outputs', userid, zipfp.split('/')[-1])


if __name__ == '__main__':
    arglen = len(sys.argv)
    if arglen == 2 or arglen == 3:
        recon_id = sys.argv[1]
        exportpath = sys.argv[2] if arglen == 3 else ''
        ReconExport()._exportrecon(recon_id, exportpath)
    else:
        print('USAGE:')
        print('   python exportRecon.py <RECON_ID> <EXPORT_PATH>')

