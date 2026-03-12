import hashframe
logger = hashframe.logger.Logger.getInstance("smartrecon")
import re
import sys
import traceback
import numpy as np
import pandas as pd


class FilterExecutor:
    def __init__(self):
        # Dont remove as this removes the import for optimization
        type(64.0) == np.float64

    def run(self, df, expressions, payload={}, resultkey=''):
        if payload:
            payload[resultkey + "@BeforeFilter"] = len(df)
        for expression in expressions:
            try:
                payload[resultkey + "@BeforeFilter " + expression] = len(df)

                # check to avoid "ValueError: cannot set a frame with no defined index and a scalar"
                if isinstance(df, pd.DataFrame) and df.empty:
                    continue

                logger.info("Evaluation expression %s" % expression)

                expression = expression.strip()
                print("Evaluation expression %s" % expression)
                print("BEFORE EXPRESSION:%s" % len(df))
                # left = expression.split(' = ')[0]
                # expression = expression.split(' = ')[-1]
                # exec(left + '=' + expression + ';newdf=df')

                exec(expression + ';newdf=df')

                df = locals()['newdf']
                print("AFTER EXPRESSION:%s" % len(df))
                payload[resultkey + "@AfterFilter " + expression] = df
            except Exception as e:
                print(e)
                payload[resultkey + "@AfterFilter " + expression] = "Exception in", expression, e
                #logger.info(f"Exception:{e} Traceback:{traceback.format_exc()}")
                raise ValueError('Error Evaluting expression %s' % expression)
        return df
