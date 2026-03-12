import sys
import json
import uuid
import consul
import os

dataClasses = {"feed_params": {"CSV": ['skiprows', 'skipfooter', 'delimiter'],
                               "Excel": ['skiprows', 'skipfooter','sheetNames'],
                               'SFMSMultiSheet': ['skiprows', 'skipfooter', 'FooterKey', 'columnNames'],
                               'XML': ['query']},
               "mongoHost": "my-mongodb",
               "dbName":"smartrecon",
               "envPath": "/opt/ngerecon/env3/bin/python",
               "flowRunner": "/opt/ngerecon/wizard/wizard-flask/FlowRunner.py",
               "mftpath": "/opt/ngerecon/mft/",
               "contentDir": "",
               "key": "HjKlEdulcnI#h$ah",
               "iv": "RjiclAt#$fc!wldS",
               "loginCount": 5,
               "redisServer": "localhost",
               "basepath": "",
               "uploadDir": {
                   "file": "/usr/share/nginx/www/ngerecon/ui/files/uploads",
                   "image": "/usr/share/nginx/www/ngerecon/ui/files/reconImg",
                   "filter": "/usr/share/nginx/www/ngerecon/ui/files/filters",
                   "source": "/usr/share/nginx/www/ngerecon/ui/files/source",
                   "download": "/usr/share/nginx/www/ngerecon/ui/files/Outputs",
                   "scripts": "/usr/share/nginx/smartrecon_v/customscripts"
               },
               "sourceRefMapper": {
                   "From": "from",
                   "To": "to",
                   "Description": "fileColumn",
                   "DataType": "dataType",
                   "DatePattern": "datePattern"
               },
               "roles": {
                   "Authorization": "Reconcilation",
                   "Reconcilation": "Authorization"
               },
               "fileproperties": {
                   "CSV": {
                       "types": ["txt", "lst", "csv", "dfr"],
                       "delimiter": [",", "|", ";"]
                   },
                   "Excel": {
                       "types": ["xlsx", "xls"]
                   },
                   "XML": {
                       "types": ["xml"]
                   },
                   "FixedFormat": {
                       "types": ["txt", "lst"],
                       "delimiter": [",", " "]
                   },
                   "SWIFT": {
                       "types": ["MSG"],
                       "delimiter": []
                   }
               },
               "checkforDelimiter": {
                    "listOfNonDelimitedTypes": ["xls", "xlsx", "xml"]
               },
               "extensionCheck": ["txt", "lst", "csv", "xls", "xlsx", "xml", "dfr"],
               "generic/api/sessionTimeout": 3600,
               "generic/api/cookieName": "ngerecon",
               "generic/api/flaskBaseUrl": "/api",
               "generic/api/secretKey": str(uuid.uuid4()),
               "generic/api/salt": str(uuid.uuid4()),
               "generic/logger/baseDir": "logs",
               "generic/logger/maxBytes": 100000000,
               "generic/logger/maxCount": 5,
               "database/dbconnection/redishost": {'hostname': 'localhost', 'port': 6379},
               "database/settings/defaulttasks": {'createMFASecret': 'createMFASecret', 'validateTFA': 'validateTFA',
                                                  'removeTFA': 'removeTFA'},
               "database/db/oauth_support": ["LocalAuth", "GoogleAuth", "Office365Auth"],
               "database/db/oauth_support_localauth": {"product": "LocalAuth", "validationRequired": False,
                                                       "inputKeys": [],
                                                       "defaultValues": {"login_type": "LocalAuth", "client_id": "", "client_secret": ""}},
               "database/db/oauth_support_googleauth": {"product": "GoogleAuth", "validationRequired": False,
                                                        "inputKeys": [{"label": "Client ID", "key": 'client_id', 'type': 'text', 'required': True,
                                                        'errmsg': 'Please input Google Client ID'},
                                                                      {"label": "Client Secret", "key": 'client_secret', 'type': 'password',
                                                                       'required': True, 'errmsg': 'Please input Google Client Secret'}],
                                                        "defaultValues": {"login_type": "GoogleAuth"}},
               "database/db/oauth_support_office365auth": {"product": "Office365", "validationRequired": False,
                                                           "inputKeys": [{"label": "Client ID", "key": 'client_id', 'type': 'text', 'required': True,
                                                                          'errmsg': 'Please input Office365 Client ID'},
                                                                         {"label": "Tenant ID", "key": 'tenant', 'type': 'password', 'required': True,
                                                                          'errmsg': 'Please input Office365 TenantID'},
                                                                         {"label": "Client Secret", "key": 'client_secret', 'type': 'password', 'required': True,
                                                                          'errmsg': 'Please input Office365 Client Secret'}],
                                                           "defaultValues": {"login_type": "Office365"}},
               "database/settings/integrationproducts": ['email'],
               "database/db/integrations": {'ticket': [], 'product': [],
                                            'alert': [{'product': 'email', 'image': 'email', 'display': 'Email'}]},
               "database/db/integration_email": {'product': 'Email', "validationRequired": True, 'companyMapping': True,
                                                 'selectOrg': True,
                                                 "display": "Email Integration For Alerting",
                                                 'inputKeys': [
                                                  {
                                                      "label": "SMTP Host",
                                                      "key": "smtp_host",
                                                      "type": "text",
                                                      "required": True,
                                                      "errmsg": "Please enter SMTP Host"
                                                  },
                                                  {
                                                      "label": "SMTP Port",
                                                      "key": "smtp_port",
                                                      "type": "number",
                                                      "min": 1,
                                                      "max": 65535,
                                                      "required": True,
                                                      "errmsg": "Please enter SMTP Port"
                                                  },
                                                  {
                                                      "label": "SMTP Username",
                                                      "key": "smtp_username",
                                                      "type": "text",
                                                      "required": True,
                                                      "errmsg": "Please enter SMTP Username"
                                                  },
                                                  {
                                                      "label": "Test Address",
                                                      "key": "smtp_from_addr",
                                                      "type": "text",
                                                      "required": True,
                                                      "errmsg": "Please enter Email Addres For Sending Test Email"
                                                  },
                                                  {
                                                      "label": "SMTP SSL",
                                                      "key": "smtp_ssl",
                                                      "type": "checkbox",
                                                      "required": True,
                                                      "errmsg": "Enable / Disable SSL Over SMTP"
                                                  },
                                                  {
                                                      "label": "SMTP Password",
                                                      "key": "smtp_password",
                                                      "type": "password",
                                                      "required": True,
                                                      "errmsg": "Please enter SMTP Password"
                                                  },
                                              ],
                                              'defaultValues': {},
                                              'validationApi': 'integrations/api/product_mapping/dummy/validateEmailCredentials',
                                              'validationData': {'params': {}}},
               "database/db/roles": {'family': {'type': 'string', 'default': 'roles'},
                                     'species': {'type': 'string', 'default': 'roles'},
                                     'isSystemDefined': {'type': 'boolean'},
                                     'internalUse': {'type': 'boolean'},
                                     'role': {'type': 'string'},
                                     'roleDesc': {'type': 'string'},
                                     'tasks': {'type': 'list'}},
               "database/db/acls": {'family': {'type': 'string', 'default': 'acls'},
                                    'species': {'type': 'string', 'default': 'acls'},
                                    'name': {'type': 'string'},
                                    'userId': {'type': 'string'},
                                    'acls': {'type': 'dict'}},
               "database/db/tasks": {'family': {'type': 'string', 'default': 'tasks'},
                                     'species': {'type': 'string', 'default': 'tasks'},
                                     'group': {'type': 'string'},
                                     'product': {'type': 'string'},
                                     'taskName': {'type': 'string'},
                                     'displayName': {'type': 'string'}},
               "database/db/scheduler": {"family": {"type": "string", 'default': 'scheduler'},
                                         "species": {"type": "string", "default": "scheduler"},
                                         'siteid': {'type': 'string'},
                                         'reconId': {'type': 'list'},
                                         'name': {'type': 'string'},
                                         'scanType': {'type': 'string'},
                                         'assets': {'type': 'list'},
                                         'scheduler': {'type': 'string'},
                                         'sublevel': {'type': 'boolean'},
                                         'subvalue': {'type': 'list'},
                                         'week': {'type': 'list'},
                                         'weekDays': {'type': 'list'},
                                         'emails': {'type': 'list'},
                                         'months': {'type': 'list'},
                                         'days': {'type': 'list'},
                                         'mins': {'type': 'list'},
                                         'hour': {'type': 'list'},
                                         'active': {'type': 'boolean'}},
               "database/db/login_audit": {'family': {'default': 'loginaudit', 'type': 'string'},
                                            'species': {'default': 'loginaudit', 'type': 'string'},
                                            'isDesktopDevice': {'type': 'boolean'},
                                            'email': {'type': 'string'},
                                            'isTablet': {'type': 'boolean'},
                                            'os_version': {'type': 'string'},
                                            'browser_version': {'type': 'string'},
                                            'businessName': {'type': 'string'},
                                            'businessWebsite': {'type': 'string'},
                                            'city': {'type': 'string'},
                                            'continent': {'type': 'string'},
                                            'country': {'type': 'string'},
                                            'countryCode': {'type': 'string'},
                                            'ipName': {'type': 'string'},
                                            'ipType': {'type': 'string'},
                                            'isp': {'type': 'string'},
                                            'lat': {'type': 'string'},
                                            'lon': {'type': 'string'},
                                            'org': {'type': 'string'},
                                            'query': {'type': 'string'},
                                            'region': {'type': 'string'},
                                            'status': {'type': 'string'},
                                            'msg': {'type': 'string'},
                                            'device': {'type': 'string'},
                                            'os': {'type': 'string'},
                                            'isMobile': {'type': 'boolean'},
                                            'userAgent': {'type': 'string'},
                                            'browser': {'type': 'string'}},
               "database/db/system_audit": {'family': {'default': 'systemaudit', 'type': 'string'},
                                            'species': {'default': 'systemaudit', 'type': 'string'},
                                            'email': {'type': 'string'},
                                            'type': {'type': 'string'},
                                            'actionStatus': {'type': 'boolean'},
                                            'reason': {'type': 'string'},
                                            'msg': {'type': 'string'}},
               "database/db/recon_alerts": {"family": {"type": "string", 'default': 'alerts'},
                                            "species": {"type": "string", "default": "alerts"},
                                            "alert_type": {"type": "string"},
                                            "msg": {"type": "string"},
                                            "alert_status": {"type": "string"},
                                            "reconid": {"type": "string"},
                                            "siteid": {"type": "string"},
                                            "uniqueKey": {"type": "string"},
                                            'endTime': {'type': 'date'}},
               "database/db/users": {'family': {'type': 'string', 'default': 'users'},
                                     'species': {'type': 'string', 'default': 'users'},
                                     'first_name': {'type': 'string'},
                                     'isApiUser': {'type': 'boolean'},
                                     'last_name': {'type': 'string'},
                                     'email': {'type': 'string'},
                                     'password': {'type': 'string'},
                                     'mfaSecret': {'type': 'string'},
                                     'isMFAEnabled': {'type': 'boolean'},
                                     'role': {'type': 'string'},
                                     'roleid': {'type': 'string'},
                                     'activated': {'type': 'boolean'},
                                     'isSystemDefined': {'type': 'boolean'},
                                     'internalUse': {'type': 'boolean'},
                                     'activatekey': {'type': 'string'},
                                     'resetkey': {'type': 'string'},
                                     'resetexpiry': {'type': 'integer'},
                                     'apiKey': {'type': 'string'}},
               "database/db/recons": {'family': {'type': 'string', 'default': 'recon'},
                                      'species': {'type': 'string', 'default': 'recon'},
                                      '_id': {'type': 'string'},
                                      'reconName': {'type': 'string'},
                                      'reconProcess': {'type': 'string'},
                                      'reconId': {'type': 'string'},
                                      'sources': {'type': 'list'},
                                      'displayColumns': {'type': 'list'},
                                      'currentStmtDate': {'type': 'string'},
                                      'prevStmtDate': {'type': 'string'}}
               }


def main():
    client = consul.Consul(os.environ['CONSUL_URL'])
    print(sys.argv)

    # TODO: Get confirmation before update also provide option to review and update
    for k, v in dataClasses.items():
        print(k)
        client.kv.put(k, json.dumps(v))

    # updating nodes template into consul
    with open('nodestemplate.json') as f:
        templatedata = json.load(f)
    client.kv.put('nodestemplate', json.dumps(templatedata))


if __name__ == "__main__":
    main()
