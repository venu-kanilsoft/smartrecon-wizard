import hashframe
import os
import sys
import bson
import json
import string
import random
import shutil
import pyminizip
# import base64
import zipfile

from bs4 import BeautifulSoup
import email
import imaplib
import os
import email.header
import datetime
from datetime import timedelta
from detect_delimiter import detect
import pandas as pd
import prerecon
import py7zr

#class
class EmailLoader():
    def __init__(self):
        param = None

    def getType(self):
        return "EMAIL"

#loading file from mail
    def loadFile(self, username, password, key, value, path=None,filepassword=None):
        try:
            con = imaplib.IMAP4_SSL("imap.gmail.com")
            con.login(username, password)
            print('Connected to Mail')
        except:
            print('Error In Login Deatils')
            print('CHECK YOUR EMAIL AND PASSWORD')
            print('username: %s'%username)
            print('password: %s'%password)
            return False,'Error In Login Deatils'
        con.select('inbox')

        #Searching for given key, value
        result, matches = con.search(None, key, '"{}"'.format(value))
        bodylines=[]
        tables_in_body=[]
        attachments=[]
        down_file_paths={}
        D_frames={}

        match_mails = matches[0].split()
        print('Mails matched count: %s' % len(match_mails))
        m = 0
        #getting each mail data
        for num in match_mails:
            typ, data = con.fetch(num, '(RFC822)')

            #getting the mail data
            message = email.message_from_string(data[0][1].decode('utf-8'))
            for text in message.walk():
                # plain text in mail data
                if text.get_content_type() == 'text/plain':
                    body = text.get_payload()
                    #getting email recived Date and Time
                    reqDate = email.header.decode_header(message['Date'])
                    if len(reqDate[0][0].split()[1]) == 1:
                        recDate = str(0) + str(reqDate[0][0].split()[1]) + str(reqDate[0][0].split()[2]) + str(
                            reqDate[0][0].split()[3])
                    else:
                        recDate = str(reqDate[0][0].split()[1]) + str(reqDate[0][0].split()[2]) + str(
                            reqDate[0][0].split()[3])
                    m = m + 1
                    print('-' * 100)
                    print("Mail From: %s" % message['from'])
                    print("Mail Subject: %s" % message['subject'])
                    print('Mail Recived Date: %s' % recDate)
                    recivedtime=reqDate[0][0].split()[4][:-3]
                    print('Mail Recived Time: %s'%recivedtime)
                    #walking through message
                    for part in message.walk():
                        content_type = text.get_content_type()
                        if content_type == "message/rfc822":
                            for eml_part in text.walk():
                                content_type = eml_part.get_content_type()
                                #taking body part in html
                                if content_type == "text/html":
                                    body = eml_part.get_payload(decode=True)
                                    soup = BeautifulSoup(body, 'lxml')
                                    #finding tables in body, converting them to df
                                    table = soup.find_all('table')
                                    for table in table:
                                        try:
                                            #finding all <p> tags and adding that data to a list
                                            para = table.find_all('p')
                                            paragraphs = []
                                            for line in para:
                                                paragraphs.append(str(line))
                                                tablelist = []
                                                import re
                                                for i in paragraphs:
                                                    tablelist.append(re.compile(r'<[^>]+>').sub('', i))
                                                tabledict = {tablelist[i]: [tablelist[i + 1]] for i in
                                                     range(0, len(tablelist), 2)}
                                                tables_in_body.append(pd.DataFrame.from_dict(tabledict))
                                        except:
                                            print('ERROR IN CREATING DATAFRAME')
                                    #deleting the tables in body
                                    for tab in soup("table"):
                                        tab.decompose()
                                    paralines = []
                                    ptag = soup.find_all('p')
                                    for x in ptag:
                                        paralines.append(str(x))
                                    import re
                                    #appending body lines to bodylines list
                                    for i in paralines:
                                        bodylines.append(re.compile(r'<[^>]+>').sub('', i))
                                    #appending df's which create from tables to bodylines list
                                    bodylines.append(tables_in_body[:])

                        #dealing with attachments
                        if part.get_content_maintype() != 'multipart' and part.get('Content-Disposition') is not None:
                            fileName = part.get_filename()
                            attachments.append(fileName)
                            ftype = fileName.split('.')[-1]
                            if path:
                                if os.path.isdir(path):
                                    os.system('chmod -R 777 %s' % path)
                                    if os.path.isdir(path):
                                        letters = string.ascii_lowercase
                                        result_str = ''.join(random.choice(letters) for i in range(8))
                                        extractpath = os.path.join(path, result_str)
                                        #creating a random folder in given path
                                        os.mkdir(extractpath)
                                        os.system('chmod -R 777 %s' % extractpath)
                                        filePath = os.path.join(extractpath, fileName)
                                        # with open(filePath,"wb") as l:
                                            # l.write('eggs.txt')
                                        if not os.path.isfile(filePath):
                                            f_path = open(filePath, 'wb')
                                            f_path.write(part.get_payload(decode=True))
                                            f_path.close()
                                            down_file_paths[fileName] = extractpath
                                            os.system('chmod -R 777 %s' % filePath)
                                            print("Downloaded FileName: %s" % fileName)
                                            print("Downloaded Path: %s" % extractpath)
                                        if ftype in ['zip','7z']:
                                            if ftype == 'zip':
                                                try:
                                                    with zipfile.ZipFile(filePath, 'r') as z:
                                                        z.extractall(extractpath)
                                                    os.remove(filePath)
                                                    os.system('chmod -R 777 %s' % extractpath)
                                                except:
                                                    print('Unable to extract ZIP')
                                                    return False,'Unable to extract ZIP'
                                            elif ftype=='7z':
                                                try:
                                                    with py7zr.SevenZipFile(filePath, mode='r',
                                                                            password=filepassword) as z:
                                                        z.extractall(extractpath)
                                                except:
                                                    print('Unable to extract ZIP')
                                                    return False,'Unable to extract ZIP'
        con.close()
        con.logout()
        os.system('chmod -R 777 %s' % path)
        print('-----------------Connection LogOut-----------------------')
        status,filesdeatils=self.gettingdeatilsof_files(down_file_paths)
        if status:
            print('filesdeatils==='*30)
            print(filesdeatils)
            for f in filesdeatils:
                #print(f)
                if f['loadername']:
                    if f['loadername'] == 'ExcelLoader':
                        loaderObj = eval('prerecon.' + f['loadername'])()
                        if not loaderObj:
                            return False, "Unable to find suitable loader to read file"
                        status, df = loaderObj.loadFile(f['filename'], params={'loadtype': 'initial', 'delimeter': f['delimeter']})
                        D_frames[f['filename']] = df
                        dfkey = f['filename']

                    elif f['loadername'] == 'CSVLoader':
                        loaderObj = eval('prerecon.' + f['loadername'])()
                        if not loaderObj:
                            return False, "Unable to find suitable loader to read file"
                        a, df = loaderObj.loadFile([f['filename']], params={'loadtype': 'initial', 'delimeter': f['delimeter']})
                        D_frames[f['filename']] = df
                        dfkey = f['filename']
                else:
                    print('%s is not xlx or csv'%f['filename'])
            print(D_frames[dfkey])
            print(D_frames)
        return body,D_frames[dfkey]


    def gettingdeatilsof_files(self, file_dict):
        filedeatils = []
        for Dfilename, path in file_dict.items():
            #checking path
            if os.path.isdir(path):
                files = os.listdir(path)
                for i in files:
                    #getting file type
                    ftype = i.split('.')[-1]
                    print(ftype)
                    loadername=''
                    delimeter=''
                    if ftype == 'csv' or ftype == 'txt':
                        loadername = "CSVLoader"
                        #detecting the delimeter
                        dfilepath = os.path.join(path, i)
                        r_file = open(dfilepath, "r")
                        data = r_file.read()
                        delimeter = detect(data)
                        r_file.close()
                    elif ftype == 'xls' or ftype == 'xlsx':
                        delimeter = ''
                        loadername = "ExcelLoader"
                    else:
                        print('--------------%s file type is not xls or csv----------------'%Dfilename)
                        #return False, '%s file type is not xls or csv'

                    filedeatils.append(
                        {'filename': os.path.join(path, i), 'loadername': loadername, 'delimeter': delimeter})
            else:
                return False,"path not found"
        return True,filedeatils




