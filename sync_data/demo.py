import mysql.connector
from mysql.connector import errorcode

import pymysql
from pandas.core.interchange.from_dataframe import primitive_column_to_ndarray


def yue():
    yue_conn = pymysql.connect(
                host='zhidu1.rwlb.rds.aliyuncs.com',  # 连接主机, 默认127.0.0.1
                user='re_puchen_pro_zhidu',  # 用户名
                passwd='ErbLtQhD5gloHwj',  # 密码
                port=3306,  # 端口，默认为3306
                db='xt_business_data',  # 数据库名称
                charset='utf8'  # 字符编码
            )
    # 生成游标对象 cursor
    cursor = yue_conn.cursor()
    print(cursor)
    return cursor


if __name__ == '__main__':
    aa=yue()
    print(aa)