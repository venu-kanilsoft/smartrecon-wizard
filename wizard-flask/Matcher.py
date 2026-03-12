import sys
import uuid
import numpy as np
import pandas as pd
from itertools import combinations


itercount = 0
sys.setrecursionlimit(10**6)


def run_to_sum(sortednums, sum_val, sumpool):
    global itercount
    if itercount > 1000000:
        return False, []
    itercount += 1
    arrayvalue = sum(sortednums)
    difference = arrayvalue-sum_val
    if len(sortednums) < 2:
        return False, []
    if difference > 0:
        if difference in sortednums:
            sortednums.remove(difference)
            return True, sortednums
        else:
            sumpool.append(sortednums[-1])
            sortednums = sortednums[0:-1]
            if len(sortednums) > 2:
                return run_to_sum(sortednums, sum_val, sumpool)
            else:
                return False, []
    elif difference < 0:
        difference = difference *- 1
        for i in range(len(sumpool)-1, 0, -1):
            if sumpool[i]-difference in sortednums:
                sortednums.remove(sumpool[i]-difference)
                sortednums.append(sumpool[i])
                return True, sortednums
            else:
                status, nums = run_to_sum(sortednums,sumpool[i]-difference,[])
                if status:
                    for x in nums:
                        sortednums.remove(x)
                    sortednums.append(sumpool[i])
                    return True, sortednums
        return False, []
    else:
        return True, sortednums


class Matcher(object):
    def __init__(self):
        self.accumulator = dict()

    def find_sum_in_list(self, numbers, target):
        for x in range(len(numbers), 0, -1):
            return [combo for combo in combinations(numbers, x) if sum(combo) == target]

    def bucketMatch(self, left, right, leftmatchColumns, leftbucketColumns, rightmatchColumns, rightbucketColumns,
                    bucketside):
        print ("Came into bucket match")
        print(bucketside)
        
        if leftmatchColumns and rightmatchColumns:
            final = left.merge(right, right_on=rightmatchColumns, left_on=leftmatchColumns, how='outer',
                               suffixes=('_right', '_left'), indicator=True)
            final.to_csv('/tmp/finaldf.csv')
            final = final[final['_merge'] == 'both']
            # Derive left, right from matched data
            left = final[final['left_link_id'] != np.nan]
            right = final[final['right_link_id'] != np.nan]
        left['matched'] = False
        right['matched'] = False

        leftm = left.to_dict(orient='records')
        rightm = right.to_dict(orient='records')
        


        if bucketside == 'left':
            for rightjson in rightm:
                sumamt = rightjson[rightbucketColumns[0]]
                unmatchedleft = left.loc[left['matched'] == False]
                bucketlist = unmatchedleft[leftbucketColumns[0]].to_list()

                status, matchlist = run_to_sum(bucketlist, sumamt, [])

                if not status:
                    continue

                right.loc[right['right_link_id'] == rightjson['right_link_id'], 'matched'] = True
                for matchkey in matchlist:
                    df_match_indexes = left[(left[leftbucketColumns[0]] == matchkey) & (left['matched'] != True)].index.values
                    # df_match_indexes = left[left[leftbucketColumns[0]] == matchkey].index.values
                    for i in range(0, len(df_match_indexes)):
                        left.loc[df_match_indexes[i], 'matched'] = True
                        # left.loc[df_match_indexes[i], 'right_link_id'] = rightjson['right_link_id']
                        # break
        #bucketside='right'
        
        if bucketside == 'right':
            for leftjson in leftm:
                sumamt = leftjson[leftbucketColumns[0]]
                unmatchedright = right.loc[right['matched'] == False]
                bucketlist = unmatchedright[rightbucketColumns[0]].to_list()
                status, matchlist = run_to_sum(bucketlist, sumamt, [])
                if not status:
                    continue

                left.loc[left['left_link_id'] == leftjson['left_link_id'], 'matched'] = True
                for matchkey in matchlist:
                    df_match_indexes = right[(right[rightbucketColumns[0]] == matchkey) & (right['matched'] != True)].index.values
                    # df_match_indexes = right[right[rightbucketColumns[0]] == matchkey].index.values
                    for i in range(0, len(df_match_indexes)):
                        right.loc[df_match_indexes[i], 'matched'] = True
                        # right.loc[df_match_indexes[i], 'left_link_id'] = leftjson['left_link_id']
                        # break

        left = left[left['matched'] == True]
        right = right[right['matched'] == True]
        print("%s BUCKET MATCHING LEFT MATCHED:%s RIGHT MATCHED:%s" % (bucketside.title(), len(left), len(right)))
        # just concat bot the data frames as the match function will take care of merging back to the original data
        return pd.concat([left, right])

    def match(self, left=None, right=None, leftsumColumns=[], rightsumColumns=[], leftmatchColumns=[],
              rightmatchColumns=[], isToleranceMatch=False, toleranceValue=None, isBucketMatch=False, bucketside='left',
              duplicateMatch=False):
        left_columns = leftmatchColumns + leftsumColumns
        right_columns = rightmatchColumns + rightsumColumns

        # No data found in either of frame return others as un-matched
        if left.empty or right.empty:
            left['Matched'], right['Matched'] = 'UNMATCHED', 'UNMATCHED'

        leftduplicateddf = pd.DataFrame()
        rightduplicateddf = pd.DataFrame()
        if (not leftsumColumns) and (not rightsumColumns) and duplicateMatch:
            leftduplicated = left[left.duplicated(subset=left_columns, keep='first')]
            rightduplicated = right[right.duplicated(subset=right_columns, keep='first')]

            left = left.drop_duplicates(subset=left_columns, keep='first')
            right = right.drop_duplicates(subset=right_columns, keep='first')

            leftjsonrecords = leftduplicated.to_dict('records')
            rightjsonrecords = rightduplicated.to_dict('records')
            for leftjson in leftjsonrecords:
                for rightjson in rightjsonrecords:
                    columnMatchcount = 0
                    if rightjson.get("Matched", False):
                        # Already Matched
                        continue
                    for i in range(0, len(leftmatchColumns)):
                        if leftjson[leftmatchColumns[i]] != rightjson[rightmatchColumns[i]]:
                            continue
                        else:
                            columnMatchcount += 1
                    if columnMatchcount == len(leftmatchColumns):
                        rightjson["Matched"] = True
                        leftjson["Matched"] = True
                        rightjson['LINK_ID'] = str(uuid.uuid4().int & (1 << 64) - 1)
                        leftjson['LINK_ID'] = rightjson['LINK_ID']
                        rightjson['_merge'] = "both"
                        leftjson['_merge'] = "both"
                        break
                    else:
                        leftjson['_merge'] = "left_only"
            for rightjson in rightjsonrecords:
                if rightjson.get("Matched", False) is False:
                    rightjson['_merge'] = "right_only"

            leftduplicateddf = pd.DataFrame(leftjsonrecords)
            rightduplicateddf = pd.DataFrame(rightjsonrecords)

        left_columns = leftsumColumns + leftmatchColumns
        right_columns = rightsumColumns + rightmatchColumns

        left.drop(columns=['left_link_id', 'right_link_id', 'leftgrpId', 'rightgrpId'], inplace=True,
                  axis=1, errors='ignore')
        right.drop(columns=['left_link_id', 'right_link_id', 'leftgrpId', 'rightgrpId'], inplace=True,
                   axis=1, errors='ignore')

        # Adding the LINK_ID for matching
        left['left_link_id'] = left['LINK_ID']
        left_columns += ['left_link_id']
        right['right_link_id'] = right['LINK_ID']
        right_columns += ['right_link_id']

        if leftsumColumns:
            # converting the sum columns to float64
            # for col in leftsumColumns:
            #    if left[col].dtype != np.float64:
            #        left[col] = left[col].astype(np.float64)

            left['leftgrpId'] = left.groupby(leftsumColumns).ngroup().add(1)
            left['leftgrpId'] = left['leftgrpId'].astype(str)
            left['leftgrpId'] = 'grpId-' + left['leftgrpId']
            
            leftworking = left[left_columns + ['leftgrpId']]
            leftworking = leftworking.groupby(leftsumColumns + ['leftgrpId']).sum().reset_index()
            for c in leftsumColumns:
                if leftworking[c].dtype not in [str]:
                    leftworking[c]=leftworking[c].astype(str)
            for i in leftmatchColumns:
                if leftworking[i].dtype not in [np.float64, np.int64]:
                   print('leftworking changeing to float',leftworking[i],leftworking[i].dtype)
                   leftworking[i] = leftworking[i].apply(lambda x: convertStringToFloat.formatStringToFloat(x))
        else:
            leftworking = left[left_columns]
        if rightsumColumns:
            # converting the sum columns to float64
            # for col in rightsumColumns:
            #    if right[col].dtype != np.float64:
            #        right[col] = right[col].astype(np.float64)

            right['rightgrpId'] = right.groupby(rightsumColumns).ngroup().add(1)
            right['rightgrpId'] = right['rightgrpId'].astype(str)
            right['rightgrpId'] = 'grpId-' + right['rightgrpId']
            
            rightworking = right[right_columns + ['rightgrpId']]
            rightworking = rightworking.groupby(rightsumColumns + ['rightgrpId']).sum().reset_index()
            for c in rightsumColumns:
                if rightworking[c].dtype not in [str]:
                    rightworking[c]=rightworking[c].astype(str)
            if len(rightsumColumns)>0:
                for c in rightmatchColumns:
                    if rightworking[c].dtype not in [str]:
                        rightworking[c]=rightworking[c].astype(float)
        else:
            rightworking = right[right_columns]
        # Incase of carry forward disable do not add carry forward indicator columns
        if 'CARRY_FORWARD' in left.columns:
            leftworking['left_carryforward'] = left['CARRY_FORWARD']
            left_cf_column = ['left_carryforward']
        else:
            left_cf_column = []

        if 'CARRY_FORWARD' in right.columns:
            rightworking['right_carryforward'] = right['CARRY_FORWARD']
            right_cf_column = ['right_carryforward']
        else:
            right_cf_column = []

        matched = pd.DataFrame()
        if isToleranceMatch or isBucketMatch:
            lefttolmatchcols = []
            lefttolcols = []
            righttolmatchcols = []
            righttolcols = []
            for lc in left_columns:
                if 'link_id' in lc:
                    continue
                ldtype = leftworking[lc].dtype
                if ldtype == np.float64:
                    lefttolcols.append(lc)
                else:
                    lefttolmatchcols.append(lc)
            for rc in right_columns:
                if 'link_id' in rc:
                    continue
                rdtype = rightworking[rc].dtype
                if rdtype == np.float64:
                    righttolcols.append(rc)
                else:
                    righttolmatchcols.append(rc)
            if isToleranceMatch:
                matched = self.toleranceMatch(rightworking, leftworking, lefttolmatchcols, lefttolcols,
                                              righttolmatchcols, righttolcols, toleranceValue)
            if isBucketMatch:
                leftworking.to_csv('leftworkdf.csv',index=False)
                rightworking.to_csv('rightworkdf.csv',index=False)
                matched = self.bucketMatch(leftworking, rightworking, lefttolmatchcols, lefttolcols,
                                           righttolmatchcols, righttolcols, bucketside)
        else:
            if 'left_link_id' in left_columns:
                left_columns.remove('left_link_id')
            if 'right_link_id' in right_columns:
                right_columns.remove('right_link_id')

            print('-' * 30)
            print(leftworking.columns)
            print(f"Left Input:{len(leftworking)} Right Input:{len(rightworking)}")
            print(left_columns, [leftworking[x].dtype for x in left_columns])
            print(right_columns, [rightworking[x].dtype for x in right_columns])
            print('-' * 30)

            finalworking = leftworking.merge(rightworking, how="outer", left_on=left_columns,
                                             right_on=right_columns, indicator=True, suffixes=('', '_y'))

            for col in finalworking.columns.values:
                if col.endswith("_y"):
                    del finalworking[col]

            matched = finalworking[finalworking["_merge"] == "both"]
        if '_merge' in matched.columns:
            del matched['_merge']

        if leftsumColumns:
            leftmatchColumns = list(set(leftmatchColumns) - set(leftsumColumns))

        if rightsumColumns:
            rightmatchColumns = list(set(rightmatchColumns) - set(rightsumColumns))

        if not matched.empty:
            matchcols = []
            if 'rightgrpId' in matched.columns:
                matchcols.append('rightgrpId')
            if 'leftgrpId' in matched.columns:
                matchcols.append('leftgrpId')

            if 'left_link_id' in matched.columns:
                matchcols.append('left_link_id')
            if 'right_link_id' in matched.columns:
                matchcols.append('right_link_id')

            if 'leftgrpId' in leftworking.columns:
                left = left.merge(matched[matchcols], how='left', on='leftgrpId', indicator=True)
            else:
                left = left.merge(matched[matchcols], how='left', on='left_link_id', indicator=True)

            if 'rightgrpId' in rightworking.columns:
                right = right.merge(matched[matchcols], how='left', on='rightgrpId', indicator=True)
            else:
                right = right.merge(matched[matchcols], how='left', on='right_link_id', indicator=True)

        if not leftduplicateddf.empty:
            left = left.append(leftduplicateddf)
        if not rightduplicateddf.empty:
            right = right.append(rightduplicateddf)

        left['Matched'] = 'UNMATCHED'
        left['MATCHING_STATUS'] = 'UNMATCHED'
        if '_merge' in left.columns:
            left.loc[left['_merge'] == 'both', 'Matched'] = 'MATCHED'
            left.loc[left['_merge'] == 'both', 'MATCHING_STATUS'] = 'MATCHED'
            del left["_merge"]
        left.reset_index(inplace=True, drop=True)

        right['Matched'] = 'UNMATCHED'
        right['MATCHING_STATUS'] = 'UNMATCHED'
        if '_merge' in right.columns:
            right.loc[right['_merge'] == 'both', 'Matched'] = 'MATCHED'
            right.loc[right['_merge'] == 'both', 'MATCHING_STATUS'] = 'MATCHED'
            del right['_merge']
        right.reset_index(inplace=True, drop=True)

        for col in left.columns.values:
            if col.endswith("_y") or col.endswith("_x"):
                del left[col]

        for col in right.columns.values:
            if col.endswith("_y") or col.endswith("_x"):
                del right[col]

        del left['left_link_id']
        del right['right_link_id']

        # left, right = self.add_match_remarks(left, right, leftkeyColumns=leftmatchColumns, rightkeycolumns=rightmatchColumns, leftsumColumns=leftsumColumns, rightsumColumns=rightsumColumns)

        return left, right

    def add_match_remarks(self, left, right, leftkeyColumns=[], rightkeycolumns=[], leftsumColumns=[],
                          rightsumColumns=[]):

        left_len, right_len = len(left), len(right)

        left_columns = leftkeyColumns
        right_columns = rightkeycolumns

        if 'Exception Remarks' not in right.columns:
            right['Exception Remarks'] = ''

        if 'Exception Remarks' not in left.columns:
            left['Exception Remarks'] = ''

        if 'Matching Remarks' not in right.columns:
            right['Matching Remarks'] = ''

        if 'Matching Remarks' not in left.columns:
            left['Matching Remarks'] = ''

        left.loc[left['Matched'] == 'MATCHED', ['Matching Remarks', 'Exception Remarks']] = '', ''
        right.loc[right['Matched'] == 'MATCHED', ['Matching Remarks', 'Exception Remarks']] = '', ''
        # left.loc[:,['Matching Remarks','Exception Remarks']]+='(','('
        # right.loc[:,['Matching Remarks','Exception Remarks']]+='(','('
        for idx in range(0, len(left_columns)):
            left_col = left_columns[idx]
            right_col = right_columns[idx]

            left_unique = left[[left_col]].drop_duplicates(keep='first')
            right_unique = right[[right_col]].drop_duplicates(keep='first')
            print('left_on',right_col)
            print('right_on',left_col)
            print(right.dtypes)
            print(left_unique.dtypes)
            right = right.merge(left_unique, how='left', left_on=right_col, right_on=left_col,
                                indicator=True)
            left = left.merge(right_unique, how='left', left_on=left_col, right_on=right_col,
                              indicator=True)

            # r_idx = right[right_col] == Utilities().infer_dtypes(right[right_col])
            # l_idx = left[left_col] == Utilities().infer_dtypes(left[left_col])

            right[['Exception Remarks', 'Matching Remarks']] = right[['Exception Remarks', 'Matching Remarks']].fillna(
                '')
            left[['Exception Remarks', 'Matching Remarks']] = left[['Exception Remarks', 'Matching Remarks']].fillna('')

            # right.loc[r_idx, 'Exception Remarks'] += ',' + 'Blank %s' % right_col
            # left.loc[l_idx, 'Exception Remarks'] += ',' + 'Blank %s' % left_col

            right.loc[(right['_merge'] != 'both'), "Exception Remarks"] += right_col + ','
            left.loc[(left['_merge'] != 'both'), "Exception Remarks"] += left_col + ','

            right.loc[(right['_merge'] == 'both'), "Matching Remarks"] += right_col + ','
            left.loc[(left['_merge'] == 'both'), "Matching Remarks"] += left_col + ','

            # right.loc[(right['_merge'] == 'both') & (right['Matched'] == 'MATCHED'), "Exception Remarks"] = ''
            # left.loc[(left['_merge'] == 'both') & (left['Matched'] == 'MATCHED'), "Exception Remarks"] = ''

            right.drop(columns='_merge', inplace=True, errors='ignore')
            left.drop(columns='_merge', inplace=True, errors='ignore')

        left['Exception Remarks'] = left['Exception Remarks'].str.rstrip(',')
        right['Exception Remarks'] = right['Exception Remarks'].str.rstrip(',')

        left['Matching Remarks'] = left['Matching Remarks'].str.rstrip(',')
        right['Matching Remarks'] = right['Matching Remarks'].str.rstrip(',')

        # left.loc[:,['Matching Remarks','Exception Remarks']]+=')'
        # right.loc[:,['Matching Remarks','Exception Remarks']]+=')'

        # left[~left.index.isin(left.index), 'Matching Remarks'] += ','.join(left_columns)
        # right[~right.index.isin(right.index), 'Matching Remarks'] = ','.join(right_columns)
        #
        #
        # left[~left.index.isin(left.index), 'Exception Remarks'] += ','.join(left_columns)
        # right[~right.index.isin(right.index), 'Exception Remarks'] = ','.join(right_columns)

        #
        # left = pd.concat([left[left['Matched'] == 'MATCHED'], left], join_axes=[left.columns])
        # right = pd.concat([right[right['Matched'] == 'MATCHED'], right], join_axes=[right.columns])

        if len(left) != left_len or len(right) != right_len:
            print('Possible cartesian product while adding matchin remarks !!!')

        return left, right

    def toleranceMatch(self, right, left, leftmatchColumns, leftToleranceColumns, rightmatchColumns,
                       rightToleranceColumns, tolerancevalue):
        neg_tolerancevalue = tolerancevalue * -1
        print(leftmatchColumns, leftToleranceColumns)
        print(rightmatchColumns, rightToleranceColumns)
        final = left.merge(right, right_on=rightmatchColumns, left_on=leftmatchColumns, how='outer',
                           suffixes=('_right', '_left'), indicator=True)

        final = final[final['_merge'] == 'both']
        if not final.empty:
            if leftToleranceColumns == rightToleranceColumns:
                final['Tolerance Difference'] = abs(
                    final[','.join(leftToleranceColumns) + '_left'] - final[','.join(rightToleranceColumns) + '_right'])
            else:
                final['Tolerance Difference'] = abs(
                    final[','.join(leftToleranceColumns)] - final[','.join(rightToleranceColumns)])

            final.loc[(final['Tolerance Difference'].round(2) >= neg_tolerancevalue) & (final['Tolerance Difference'].round(2) <= tolerancevalue), "ToleranceMatch"] = "Yes"
            final = final[final['ToleranceMatch'] == 'Yes']

            for col in final.columns.tolist():
                if col.endswith("_left") or col.endswith("_right"):
                    del final[col]

            return final

        return pd.DataFrame()
