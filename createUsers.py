import sys
import os
import consul
import hashlib
from pymongo import MongoClient


def createUsers(domainname, emailid, firstname, lastname, password):
    client = MongoClient(os.environ['mongoUrl'])
    domainname = domainname.split('.')[0]
    db = client[domainname]
    collection = db['users']
    # hash of password
    password = hashlib.md5(password.encode('utf-8')).hexdigest()
    collection.insert_one({"ApprovalStatus": "Approved", "accountLocked": False, "loginCount": 0,
                           "userName": emailid,
                           "firstName": firstname,
                           "lastName": lastname,
                           "email": emailid,
                           "password": password,
                           "role": "Configurer"})

    # creating default recon admin
    collection.insert_one({"ApprovalStatus": "Approved", "accountLocked": False, "loginCount": 0,
                           "userName": 'reconadmin',
                           "firstName": 'recon',
                           "lastName": 'admin',
                           "email": emailid,
                           "password": password,
                           "role": "Administrator"})

    # Inserting the dbname into consul
    client = consul.Consul(os.environ['CONSUL_URL'])
    client.kv.put('dbName', domainname)


if __name__ == "__main__":
    #createUsers(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    createUsers('smartrecon.com', 'algo@smartrecon.com', 'smart', 'recon', 'admin@123')
