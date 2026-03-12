import hashframe
import os
import sys
import bson
import json
import string
import random
import shutil
import pyminizip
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

class Readmail():

	def __init__(self):
		param=None

	def read_mail(self,username,password,key,value,path=None):

		try:
			con=imaplib.IMAP4_SSL("imap.gmail.com")
			con.login(username,password)
			print('Connected to Mail')
		except:
			print('error in login deatils')
			exit()

		con.select('inbox')
		result, matches = con.search(None, key, '"{}"'.format(value))

		decode_data=[]
		clear_data=[]
		attachments=[]
		frames={}
		tabledf=[]
		match_mails=matches[0].split()
		files_paths={}
		print('Mails matched count: %s'%len(match_mails))
		m=0
		for num in match_mails:
			typ, data = con.fetch(num, '(RFC822)')

			message=email.message_from_string(data[0][1].decode('utf-8'))
			
			for text in message.walk():
				# 'text/plain' is body part in mail
				if text.get_content_type()=='text/plain':

					#getting body
					body=text.get_payload()#prerecon

					#getting Date and time
					reqDate = email.header.decode_header(message['Date'])
					if len(reqDate[0][0].split()[1]) ==1:
						recDate = str(0)+str(reqDate[0][0].split()[1]) + str(reqDate[0][0].split()[2]) + str(reqDate[0][0].split()[3])
					else:
						recDate = str(reqDate[0][0].split()[1]) + str(reqDate[0][0].split()[2]) + str(reqDate[0][0].split()[3])
					m=m+1
					print('-'*100)
					print('MAIL: %s'%m)
					print("Mail From: %s"%message['from'])
					print("Mail Subject: %s"%message['subject'])
					print('Mail Recived Date: %s'%recDate)
					print('Mail Recived Time: %s'%reqDate[0][0].split()[4][:-3])

					#getting attachment names
					# attachments=[]
					for part in message.walk():
						content_type = text.get_content_type()
						if content_type == "message/rfc822":
							for eml_part in text.walk():
								content_type = eml_part.get_content_type()
								if content_type == "text/html":
									body = eml_part.get_payload(decode=True)
								# soup = BeautifulSoup(body, 'html.parser')
								soup = BeautifulSoup(body, 'lxml')
								table = soup.find_all('table')
								
								for table in table:
									try:
										para= table.find_all('p')
										paragraphs = []
										for line in para:
											paragraphs.append(str(line))
										tablelist=[]
										import re

										for i in paragraphs:
											tablelist.append(re.compile(r'<[^>]+>').sub('', i))
										tabledict={tablelist[i]: [tablelist[i + 1]] for i in range(0, len(tablelist), 2)}
										tabledf.append(pd.DataFrame.from_dict(tabledict))
									except:
										print('ERROR IN CREATING DATAFRAME')
								
								for tab in soup("table"):
									tab.decompose()
								paralines = []
								ptag=soup.find_all('p')
								for x in ptag:
									paralines.append(str(x))
								tlist=[]
								import re
								for i in paralines:
									tlist.append(re.compile(r'<[^>]+>').sub('', i))
								tlist.append(tabledf[:])
								
						if part.get_content_maintype() != 'multipart' and part.get('Content-Disposition') is not None:
							fileName = part.get_filename()
							attachments.append(fileName)
							ftype=fileName.split('.')[-1]
							zipfiles=['zip','tar','gz','7z']
							if ftype in zipfiles:
								if path:
									filePath = os.path.join(path,fileName)
									if os.path.isdir(path):
										if ftype=='7z':
											letters = string.ascii_lowercase
											result_str = ''.join(random.choice(letters) for i in range(8))
											extractpath=os.path.join(path,result_str)
											os.mkdir(extractpath)
											os.system('chmod -R 777 %s'%extractpath)
											filePath = os.path.join(extractpath,fileName)
											if not os.path.isfile(filePath) :
												f_path= open(filePath, 'wb')
												f_path.write(text.get_payload(decode=True))
												f_path.close()
												print('*'*100)
												files_paths[fileName]=extractpath
												os.system('chmod -R 777 %s'%filePath)
												print("Downloaded FileName: %s"%fileName)
												print('Downloaded Path: %s'%extractpath)
												try:
													with py7zr.SevenZipFile(filePath, mode='r', password=filepassword) as z:
														z.extractall(extractpath)
												except:
													print('Unable to extract The ZIP')
												os.system('chmod -R 777 %s'%filePath)
												os.remove(filePath)
												print('%s File Extracted Path %s'%(fileName,extractpath))
										if ftype=='zip':
											letters = string.ascii_lowercase
											result_str = ''.join(random.choice(letters) for i in range(8))
											extractpath=os.path.join(path,result_str)
											os.mkdir(extractpath)
											os.system('chmod -R 777 %s'%extractpath)
											filePath = os.path.join(extractpath,fileName)
											if not os.path.isfile(filePath) :
												f_path= open(filePath, 'wb')
												f_path.write(text.get_payload(decode=True))
												f_path.close()
												print('*'*100)
												files_paths[fileName]=extractpath
												os.system('chmod -R 777 %s'%filePath)
												print("Downloaded FileName: %s"%fileName)
												print('Downloaded Path: %s'%extractpath)
												try:
													with zipfile.ZipFile(filePath) as z:
														z.extractall(extractpath)
												except:
													print('Unable to extract The ZIP')

							if path:
								filePath = os.path.join(path,fileName)
								if os.path.isdir(path):
									os.system('chmod -R 777 %s'%path)
									letters = string.ascii_lowercase
									result_str = ''.join(random.choice(letters) for i in range(8))
									extractpath=os.path.join(path,result_str)
									os.mkdir(extractpath)
									os.system('chmod -R 777 %s'%extractpath)
									filePath = os.path.join(extractpath,fileName)
									if not os.path.isfile(filePath) :
										f_path= open(filePath, 'wb')
										f_path.write(part.get_payload(decode=True))
										f_path.close()
										files_paths[fileName]=extractpath
									else:
										print('%s File Already Existed'%fileName)
								else:
									print('Path not Found')
									return False, 'Path not Found'
					
					print("Attachments: %s"%attachments)

					if not len(clear_data):						
						clear_data.append({'sender':message['from'], 'reciver':message['to'],'subject': message['subject'],"Received Date":recDate
							,'Received Time':str(reqDate[0][0].split()[4][:-3]), 'body':body ,'attachments':attachments,'outputpath':path})
					elif len(clear_data):
						
						#verifying duplicate mails
						for deatil in clear_data:
							if  message['from']==deatil['sender'] and message['subject']==deatil['subject'] and attachments==deatil['attachments']:
								print('Duplicate mail Detected')					
							else:
								clear_data.append({'sender':message['from'], 'reciver':message['to'],'subject': message['subject'],"Received Date":recDate
									,'Received Time':str(reqDate[0][0].split()[4][:-3]), 'body':body ,'attachments':attachments,'outputpath':path})
		con.close()
		con.logout()
		print(files_paths)
		os.system('chmod -R 777 %s'%path)
		print('---Connection LogOut---')
		filesdeatils=self.uploadfile(files_paths)
		for f in filesdeatils:
			if f['loadername']=='ExcelLoader':
				loaderObj = eval('prerecon.' + f['loadername'])()
				print(loaderObj)
				if not loaderObj:
					return False, "Unable to find suitable loader to read file"
				a,df=loaderObj.loadFile(f['filename'], params={'loadtype' : 'initial','delimeter':f['delimeter']})
				frames[f['filename']]=df
			elif f['loadername']=='CSVLoader':
				loaderObj = eval('prerecon.' + f['loadername'])()
				print(loaderObj)
				if not loaderObj:
					return False, "Unable to find suitable loader to read file"
				a,df=loaderObj.loadFile([f['filename']], params={'loadtype' : 'initial','delimeter':f['delimeter']})
				frames[f['filename']]=df
		return clear_data, frames

	#getting files from downloaded path
	def uploadfile(self,dicti):
		filedeatils=[]
		for Dfilename,path in dicti.items():
			if os.path.isdir(path):
				files=os.listdir(path)
				print(files)
				# fileType = files[0].split('.')[-1]
				for i in files:
					ftype=i.split('.')[-1]
					if ftype=='csv'or ftype=='txt':
						loadername="CSVLoader"
						#detecting delimeter
						dfilepath=os.path.join(path,i)
						r_file=open(dfilepath, "r")
						data =r_file.read()
						delimeter=detect(data)
						r_file.close()
						print(delimeter)
						# df=pd.read_csv(dfilepath,delimiter=delimeter)
					
					if ftype=='xls' or ftype=='xlsx':
						delimeter=''
						loadername="ExcelLoader"
					filedeatils.append({'filename':os.path.join(path,i),'loadername':loadername,'delimeter':delimeter})					
			else:
				return "path not found"
		return filedeatils


#a,b=Readmail().read_mail("ravillaakhil@gmail.com","akhIl@3707",'SUBJECT','hellooooooooooooooooooooooooo'
#,'/home/hash/Desktop/fmail')

#print(a)
#print('$'*100)
#print(b)
