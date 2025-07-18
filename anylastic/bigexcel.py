import pandas as pd
import pymysql


from sqlalchemy import create_engine
engine = create_engine('mysql+pymysql://root:root@localhost:3306/test01')  #数据库信息
data = pd.read_csv('./drinks.csv')          #读取文件
data.to_sql('user02',engine,chunksize=100000,index=None)  #将文件写入数据库
print('存入成功！')