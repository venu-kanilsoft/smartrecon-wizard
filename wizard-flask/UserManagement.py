import hashframe
logr = hashframe.logger.Logger.getInstance("usermanagement")
import os
import re
import rstr
import flask
import shutil
import hashlib
import datetime
import smtplib
import AesEncrypt
import application
#from application import Recons, ReconExecDetailsLog
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


class Login(hashframe.NoAuthHandler):
    def create(self, doc):
        key = hashframe.config.get('key')
        iv = hashframe.config.get('iv')

        logincount = hashframe.config.get('loginCount')
        decrypt = AesEncrypt.decrypt(key, iv, doc['password']).decode('utf-8')
        decrypt = decrypt.split('/<=%+,?->/')[0]
        password = hashlib.md5(decrypt.encode('utf-8')).hexdigest()
        resp = "User not found"

        users = Users()
        # check if password is correct
        status, data = users.get({'userName': doc['userName']})
        if status:
            # Checking Approved status
            if data.get('ApprovalStatus', '') == "NotApproved":
                return False, 'User account is not approved.'

            if not data.get('isApproved', True):
                return False, "User account not approved"

            # Passsword check
            if password == data['password']:
                if data["role"] not in ["admin", "Configurer"]:
                    if 'lastPwdUpdt' in data and (datetime.datetime.now() - datetime.datetime.fromtimestamp(
                            data['lastPwdUpdt'] / 1000)).days > 45:
                        return False, 'Password Expired'

                    if data['accountLocked']:
                        return False, 'User account locked please contact Admin'

                flask.session['sessionData'] = {}
                flask.session['sessionData']['userName'] = data['userName']
                flask.session['sessionData']['email'] = data['email']
                flask.session['sessionData']['tasks'] = ['*']
                flask.session["sessionData"]["userId"] = data['_id']
                # flask.session['sessionData']['preveliges'] = data['preveliges']
                data['accountLocked'] = False
                data['loginCount'] = 0
                users.modify(data['_id'], data)
                if data.get('role'):
                    flask.session['sessionData']['role'] = data['role']
            else:
                # if Password is Wrong
                if data['role'] != 'admin':
                    if 'accountLocked' in data and data['accountLocked']:
                        return False, 'User account locked please contact Admin'

                    if 'loginCount' in data and data['loginCount'] != logincount:
                        data['loginCount'] = data['loginCount'] + 1
                        data['accountLocked'] = False
                        del data['password']
                        _, found_up = Users(hideFields=False).modify(data['_id'], data)
                        return False, 'Password is Incorrect You have ' + str(
                            logincount - data['loginCount']) + ' attempts left'

                    elif 'loginCount' in data and data['loginCount'] == logincount:
                        data['accountLocked'] = True
                        del data['password']
                        _, found_up = Users(hideFields=False).modify(data['_id'], data)
                        return False, 'User account locked please contact Admin'

                    else:
                        data['loginCount'] = 1
                        data['accountLocked'] = False
                        del data['password']
                        _, found_up = Users(hideFields=False).modify(data['_id'], data)
                    return False, 'Password Incorrect'
                else:
                    return False, 'Password Incorrect'

            # get all the assigned recons to session
            _, assigned_recons = self.get_assigned_recons(data['userName'])
            flask.session['sessionData'].update(assigned_recons)

            return True, flask.session['sessionData']
        return False, resp

    def get_all(self, query={}):
        if 'sessionData' in flask.session:
            return True, flask.session['sessionData']
        return False, "Logged out."

    def get_assigned_recons(self, user_name):
        users = []
        users.append(user_name)
        data = list(ReconAssignment().find({'users': {"$in": users}}))
        # status,data = ReconAssignment().getAll({'condition': {'userName': user_name}})
        assigned_recons = []
        recon_process = {}
        actions = {}
        if data:
            for r in data:
                assigned_recons.extend(r.get('reconNames', []))
                actions = {recon: r['groupRole'] for recon in assigned_recons}
                recon_details = list(application.Recons().find({"reconName": {"$in": assigned_recons}}))
                # status,recon_details = list(Recons().getAll({'condition': {"reconName": {"$in": assigned_recons}}}))
            for r in recon_details:
                if recon_process.get(r['reconProcess']) is None:
                    recon_process[r['reconProcess']] = []
                recon_process[r['reconProcess']].append({'name': r['reconName'], 'actions': actions[r['reconName']]})
                # recon_process[r['reconProcess']].append(r['reconName'])
        else:
            pass
        return True, {"reconProcess": recon_process, 'assignedRecons': assigned_recons}


class NoAuth(hashframe.NoAuthHandler):
    def createUser(self, id, query):
        users = Users()
        if users.find_one({'userName': query['userName']}):
            return False, 'UserName Already Exist'

        if users.find_one({'email': query['email']}):
            return False, "Mail Id Already Exist"

        query['lastPwdUpdt'] = int(datetime.datetime.now().strftime("%s")) * 1000
        query['password'] = hashlib.md5(query['password'].encode('utf-8')).hexdigest()
        query['ApprovalStatus'] = 'Not Approved'
        query['loginCount'] = 0
        query['accountLocked'] = False
        users.insert_one(query)
        return True, 'Success'

    def sendPasswordToMail(self, id, query):
        userDetails = Users().find_one({'userName': query['userName']})
        if userDetails:
            if userDetails['email'] == query['associatedMail']:
                password = rstr.xeger(r'[A-Z][a-z]{2}[@#$][0-9]{4}')
                email = userDetails['email']

                try:
                    smtp = smtplib.SMTP(hashframe.config.smtpServer, hashframe.config.smtpPort)
                    sender = hashframe.config.smtpMail

                    smtp.ehlo()
                    smtp.starttls()

                    smtp.login(hashframe.config.smtpMail, hashframe.config.smtpPassword)

                    recipients = userDetails['email']

                    msg = MIMEMultipart()
                    msg["From"] = sender
                    msg['To'] = recipients
                    msg["Subject"] = 'PASSWORD CHANGE'

                    body = "UserName : " + userDetails[
                        'userName'] + "Kindly Use the following PASSWORD to login" + " : " + str(password)

                    msg.attach(MIMEText(body, 'Plain'))

                    smtp.sendmail(sender, recipients, msg.as_string())
                    smtp.close()

                    logr.info('Password Change Email sent')
                except Exception as e:
                    logr.info(e)
                    logr.info('Error while sending Email')
                    return False, 'Error while sending Mail'

                del userDetails['password']
                userDetails['password'] = hashlib.md5(str(password)).hexdigest()
                Users().modify(userDetails['_id'], userDetails)
                return True, 'Password Sent To your Mail Id'
            else:
                return False, 'Please Enter Associated mail Id'
        else:
            return False, 'User Not Found'

    def updateExpirePassword(self, id, query):
        status, doc = Users().get({'userName': query['userName']})

        if 'newPassword' in query and 'oldPassword' in query:
            key = hashframe.config.get('key')
            iv = hashframe.config.get('iv')
            decryptnewPassword = AesEncrypt.decrypt(key, iv, query['newPassword'])
            decryptnewPassword = decryptnewPassword.replace('/<=%+,?->/', '')

            decryptoldPassword = AesEncrypt.decrypt(key, iv, query['oldPassword'])
            decryptoldPassword = decryptoldPassword.replace('/<=%+,?->/', '')

            newPassowrd = hashlib.md5(decryptnewPassword).hexdigest()
            oldPassword = hashlib.md5(decryptoldPassword).hexdigest()

            if doc['password'] != oldPassword:
                return False, 'Old Password is incorrect'
            doc['password'] = newPassowrd
            doc['lastPwdUpdt'] = int(datetime.datetime.now().strftime("%s")) * 1000

        Users().modify({'userName': query['userName']}, doc)
        return True, 'User Details Updated SuccessFully'


class Logout(hashframe.NoAuthHandler):
    def create(self, doc):
        userid = flask.session["sessionData"]["userId"]
        uidownloadpath = '/data/ngerecon/wizard/wizard-ui/files/Outputs/' + userid
        if os.path.exists(uidownloadpath):
            shutil.rmtree(uidownloadpath)
        flask.session.clear()
        flask.abort(401)

    def get_all(self, query={}):
        flask.session.clear()
        flask.abort(401)


class Users(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(Users, self).__init__("users", hideFields)

    def create(self, doc):
        (status, userDoc) = super(Users, self).create(doc)
        return status, userDoc

    def deleteUser(self, id, query):
        status, data = Users().delete(id)
        status, data = ReconAssignment().delete({"userName": query['userName']})
        if status:
            return True, 'DELETED'
        else:
            return False, 'error'


class ReconAudit(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        tasks = {"get_all": "get_all", "get": "get_all"}
        super(ReconAudit, self).__init__("reconaudit", hideFields, tasks=tasks)


class ReconAssignment(hashframe.MongoCollection):
    def __init__(self, hideFields=True):
        super(ReconAssignment, self).__init__("reconassignment", hideFields)

    def create(self, doc):
        (status, reconassignmentDoc) = super(ReconAssignment, self).create(doc)
        return status, reconassignmentDoc

    def deleteData(self, condition):
        (status, found) = ReconAssignment(hideFields=False).get({'_id': condition})
        return super(ReconAssignment, self).delete(condition)

    # Get Assigned Recons For logged In User
    def assignedRecons(self, id, query):
        status, assignData = ReconAssignment().getAll({'condition': {'userName': query['userName']}})
        if status and assignData['total'] == 0:
            return False, 'No Recon Assignment For this User'
        status, reconsData = application.Recons().getAll({})
        reconsList = {}
        assignedRecons = []
        for doc in assignData['data']:
            for recon in reconsData['data']:
                if recon['reconProcess'] in doc['reconProcesses']:
                    reconsList[recon['reconProcess']] = [] if recon['reconProcess'] not in reconsList.keys() else \
                        reconsList[recon['reconProcess']]
                    if recon['reconName'] in doc['reconNames']:
                        reconsList[recon['reconProcess']].append(recon['reconName'])
                        assignedRecons.append(recon['reconName'])
        detailsLog = []
        for i in assignedRecons:
            stat, logDetails = application.ReconExecDetailsLog().getLatestExeDetails(i)
            if logDetails:
                for process in reconsList:
                    if i in reconsList[process]:
                        logDetails['reconProcess'] = process
                        logDetails['statementDate'] = datetime.datetime.strftime(logDetails['statementDate'],
                                                                                 '%Y-%m-%d')
                detailsLog.append(logDetails)
            else:
                doc = {'reconName': i}
                for process in reconsList:
                    if i in reconsList[process]:
                        doc['reconProcess'] = process
                detailsLog.append(doc)
        data = {'total': len(detailsLog), 'reconsLog': detailsLog, 'data': reconsList}
        return True, data

    def getReconDetails(self):
        recondata = list(application.Recons().find({}))
        recondetails = []
        if len(recondata):
            reconAssign = ReconAssignment()
            users = []
            users.append(flask.session["sessionData"]["userName"])
            assignData = list(reconAssign.find({'users': {"$in": users}}))

            if assignData:
                for data in recondata:
                    for recon in assignData:
                        if data['reconName'] in recon['reconNames']:
                            recondetails.append(data)
        return True, recondetails

    def getUsers(self, id, query):
        usernames = []
        roles = hashframe.config.roles
        reconAssignments = list(ReconAssignment().find(
            {'groupRole': roles[query['role']], 'reconNames': {'$in': query['recons']}}))

        for i in reconAssignments:
            usernames.extend(i['users'])
        users = list(Users().find({"role": {'$ne': 'admin'}, 'ApprovalStatus': 'Approved'}))
        allUsers = [user['userName'] for user in users]
        availableUsers = list(set(allUsers) - set(usernames))
        return True, availableUsers
