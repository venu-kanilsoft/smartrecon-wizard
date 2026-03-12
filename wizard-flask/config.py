logBaseDir = '/var/log/ngerecon/'
basepath = '/data/ngerecon/smartrecon/reconengine/scripts'
# common feed_params to be extracted from the source reference.
feed_params = {"CSV": ['skiprows', 'skipfooter', 'delimiter'],
               "Excel": ['skiprows', 'skipfooter','sheetNames'],
               'SFMSMultiSheet': ['skiprows', 'skipfooter', 'FooterKey', 'columnNames'], 'XML': ['query']}
domain = 'testsmartrecon'
sftp = True
ENV_CODE = 'UAT'
SEND_SUMMARY_EMAIL = 'YES'
# SMTP_HOST= 'smtp.gmail.com'   #smtp.idfcbank.com
# SMTP_PORT= 587
SEND_SUMMARY_EMAIL = 'YES'
SMTP_START_TLS='YES'
SMTP_AUTH='YES'
# SMTP_USER='ravillaakhil@gmail.com'  #erecon.alerts
# SMTP_PASSWORD='akhIl@3707'
# SUMMARY_EMAIL_RECIPIENTS=  'prasannak@algofusiontech.com' 
# EMAIL_SENDER =  'ravillaakhil@gmail.com'   #erecon.alerts@idfcbank.com
# SUMMARY_EMAIL_RECIPIENTS=  'prasannak@algofusiontech.com'    #abc@idfcbank.com
SMTP_Connection=''
