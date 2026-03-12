import hashframe

logger = hashframe.logger.Logger.getInstance("smartrecon")

import os
import xlrd
import traceback
import numpy as np
import pandas as pd
from . import FeedLoader


class ExcelLoader(FeedLoader):
    def getType(self):
        return "Excel"

    def loadFile(self, fileNames, params):
        if 'loadtype' in params and params['loadtype'] == 'initial':
            currentFrame = pd.DataFrame()
            if os.path.exists(fileNames):
                if '.xlsb' in fileNames:
                    print(fileNames)
                    xls =  pd.ExcelFile(fileNames, engine='pyxlsb')
                    sheets = xls.sheet_names
                    if len(params['sheetno']):
                        for sh in params['sheetno']:
                            df = pd.read_excel(fileNames,sheet_name=sheets[int(sh)], error_bad_lines=False, engine='pyxlsb')
                            currentFrame=currentFrame.append(df)

                    #currentFrame = pd.read_excel(fileNames, error_bad_lines=False, delimiter=delimiter,engine='pyxlsb')
                    else:
                        return False, "Sheet No Missing"
                else:
                    currentFrame = pd.read_excel(fileNames, skipfooter=int(params.get("skipfooter", 0)),
                                             skiprows=int(params.get("skiprows", 0)))
                    currentFrame = currentFrame[0:500]
                if len(currentFrame) > 0:
                    return True, currentFrame
                else:
                    return False, 'File Is Empty'
            else:
                return False, 'File Does not exist in the specified path'

        feed_format = params['feedformat']
        date_columns = feed_format[feed_format['dataType'] == 'np.datetime64'][['fileColumn', 'datePattern']].to_dict(
            orient='records')

        # force date-time columns as string (numeric date will inferred as floats if there are blanks in read_csv)
        feed_format['dataType'] = feed_format['dataType'].str.replace('np.datetime64', 'str')

        data_types = feed_format['dataType']
        data_types = {idx: eval(d_type) for idx, d_type in enumerate(data_types) if not str(d_type) is ''}

        column_names = feed_format['fileColumn'].tolist()

        df = pd.DataFrame(columns=column_names)
        for fileName in fileNames:
            try:
                print(fileName)
                if '.xlsb' in fileName:
                    engine='pyxlsb'
                else:
                    engine = params.get('engine', None)
                logger.info("Loading excel file %s" % fileName)
              #  engine = params.get('engine', None)
                if engine:
                    sheets = [0]
                    sheetNames = [0]
                    print(sheets,sheetNames)
                else:
                    xls = xlrd.open_workbook(fileName, on_demand=True)
                    sheets = xls.sheet_names()
                    sheetNames = params.get('sheetNames').split(',') if params.get('sheetNames') is not None else [0]

                    if 0 in sheetNames:
                        sheets = [0]

                for sheet in sheets:
                    if sheet in sheetNames:
                        if column_names:
                            found = False
                            headercolumns = params.get('headerColumns', [])
                            startdata = params.get('startdata', '')
                            enddata = params.get('enddata', '')
                            filenamedataextract = params.get('filenamedataextract', [])
                            columnnames = params.get('columnNames', [])
                            if type(columnnames) == str:
                                columnnames = columnnames.split(',')
                            raw_frame = pd.read_excel(fileName, sheet_name=sheet, header=None, engine=engine)
                            filecolumncount = len(raw_frame.columns)

                            extracteddata = {}
                            dataextract = params.get('dataextract', [])
                            if dataextract:
                                for de in dataextract:
                                    cond = de.get('condition', '')
                                    condData = de.get('conditionData', '')
                                    filter = de.get('filter', '')
                                    for i in range(0, len(raw_frame)):
                                        rowcontent = raw_frame.iloc[i].fillna('').tolist()
                                        rowcontentraw = [str(val) for val in rowcontent]
                                        rowcontentraw = ' '.join(rowcontentraw)

                                        if condData in rowcontentraw:
                                            evalresp = eval("rowcontentraw.%s" % filter)
                                            if evalresp:
                                                extracteddata[condData] = evalresp.strip()
                                                break

                            if filenamedataextract:
                                for fne in filenamedataextract:
                                    cond = fne.get('condition', '')
                                    filter = fne.get('filter', '')
                                    columnName = fne.get('columnName', '')
                                    evalresp = eval("fileName.%s" % filter)
                                    if evalresp and columnName:
                                        extracteddata[columnName] = evalresp.strip()

                            if startdata:
                                # Assuming when start data is set no need to check for header columns as start data is set
                                # only when header columns are not present in file otherwise header columns are used
                                for i in range(0, len(raw_frame)):
                                    rowcontent = raw_frame.iloc[i].fillna('').str.strip().tolist()
                                    rowcontentraw = [str(val) for val in rowcontent]
                                    rowcontentraw = ' '.join(rowcontentraw)
                                    if startdata in rowcontentraw:
                                        params['skiprows'] = i + 1
                                        break

                                if headercolumns and df.empty:
                                    df = pd.DataFrame(columns=columnnames)

                            if headercolumns and not startdata:
                                for i in range(0, len(raw_frame)):
                                    rowcontent = raw_frame.iloc[i].fillna('').str.strip().tolist()
                                    # if all(x in headercolumns for x in rowcontent): # This will check for all columns to be same
                                    # if set(headercolumns) & set(rowcontent):
                                    if len(set(headercolumns) & set(rowcontent)) >= 3:
                                        found = True
                                        params['skiprows'] = i + 1

                                        if columnnames:
                                            column_names = [x.strip() if type(x) == str else x for x in columnnames]
                                        else:
                                            column_names = [x.strip() if type(x) == str else x for x in headercolumns]

                                        # [0, 'Date', 'Particulars', 'Value Date', 'Tran Ref. No', 'Tran Amount', 0, 'Debits', 'Credits', 'Balance', '']
                                        # some times the column names will be like above will replace 0 and empty string with unnamed
                                        newcolnames = []
                                        for index, cn in enumerate(column_names):
                                            if type(cn) == int or not len(cn):
                                                newcolnames.append('Unnamed: ' + str(index))
                                            else:
                                                newcolnames.append(cn)
                                        column_names = newcolnames

                                        if df.empty:
                                            df = pd.DataFrame(columns=column_names)

                                        newdt = {}
                                        for k, v in data_types.items():
                                            if k in column_names:
                                                newdt[k] = v
                                        data_types = newdt
                                        break
                            else:
                                found = True

                            if not found:
                                continue

                            if filecolumncount != len(column_names):
                                for i in range(0, filecolumncount - len(column_names)):
                                    column_names.append(str(i))

                            if len(headercolumns) == 0 and columnnames:
                                column_names = columnnames
                                if df.empty and df.columns.empty:
                                    df = pd.DataFrame(columns=column_names)

                            if enddata:
                                count = 1
                                for i in range(len(raw_frame) - 1, params.get('skiprows', 0), -1):
                                    rowcontent = raw_frame.iloc[i].fillna('').str.strip().tolist()
                                    rowcontentraw = [str(val) for val in rowcontent]
                                    rowcontentraw = ' '.join(rowcontentraw)
                                    if enddata in rowcontentraw:
                                        params['skipfooter'] = count
                                        break
                                    count += 1

                            current_frame = pd.read_excel(fileName,
                                                          skipfooter=int(params.get("skipfooter", 0)),
                                                          skiprows=int(params.get("skiprows", 0)),
                                                          header=None,
                                                          sheet_name=sheet,
                                                          usecols=list(feed_format.get('position')) or None,
                                                          names=column_names,
                                                          converters=data_types)
                            current_frame = current_frame.replace(to_replace=r'[^\x00-\x7F]+', value='', regex=True)
                            for k, v in extracteddata.items():
                                current_frame[k] = v
                        # if len(current_frame)>0:
                        # for index, data in data_types.items():
                        #    current_frame[index] = current_frame[index].astype(data)
                        # current_frame.columns = column_names
                        else:
                            current_frame = pd.read_excel(fileName, skipfooter=int(params.get("skipfooter", 0)),
                                                          skiprows=int(params.get("skiprows", 0)), sheet_name=sheet,
                                                          usecols=list(feed_format.get('position')) or None)

                        if df.empty:
                            # checking if there are any duplicate columns
                            if len(df.columns) != len(set(df.columns)):
                                df = pd.DataFrame(columns=current_frame.columns.tolist())

                        current_frame['FEED_FILE_NAME'] = fileName.split('/')[-1]
                        # df = pd.concat([df, current_frame], join_axes=[df.columns])
                        df = pd.concat([df, current_frame])
            except Exception as e:
                print(e)
                print(traceback.format_exc())
                logger.info(fileName)
                logger.info(traceback.format_exc())
                logger.info("Unable to load the file " + fileName + ".\n"
                                                                    "Please check that file is readable and is "
                                                                    "as per the configured structure.\n"
                                                                    "If problem persists contact Administrator.")
                raise ValueError("Unable to load the file " + fileName)

        if not df.empty:
            # replace non-ascii error characters, if excel contains non-ascii characters.
            df = df.replace(to_replace=r'[^\x00-\x7F]+', value='', regex=True)
            df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].applymap(lambda x: str(x).strip())
            df.loc[:, df.dtypes == object] = df.loc[:, df.dtypes == object].replace('nan', np.NaN)

            for dateCols in date_columns:
                dtpattern = dateCols["datePattern"]
                if dtpattern == '%d%m%Y':
                    df[dateCols['fileColumn']] = df[dateCols['fileColumn']].astype(str)
                    df['tdlen'] = pd.Series(df[dateCols['fileColumn']]).str.len()
                    if list(df['tdlen'].unique()) != [8]:
                        df[dateCols['fileColumn']] = df.apply(
                            lambda x: '0' + x[dateCols['fileColumn']] if x['tdlen'] == 7 else x[dateCols['fileColumn']],
                            axis=1)
                    del df['tdlen']
                df[dateCols['fileColumn']] = pd.to_datetime(df[dateCols['fileColumn']], format=dtpattern,
                                                            errors='raise')  # , errors='coerce'
            
        print(df.to_csv("/tmp/df.csv"))
        logger.info('Total Records In Excel File : %s' % str(len(df)))
        return df
    
