import pandas as pd
from narwhals import mean_horizontal
from sqlalchemy.testing.provision import drop_db

df=pd.read_csv("./drinks.csv")
# print(df.head())

# 检查重复值
aa=df.duplicated()
# print(aa)

# 删除重复值
df.drop_duplicates(inplace=True)
# df.info()

# 查找空数据
# print (df['beer_servings'].isnull())


# 清洗空数据
df.dropna()
# print(df.shape)

df.dropna(subset=['beer_servings'],inplace=True)
# print(df.head(5))

#填充空值
df.fillna(12345, inplace = True)
# print(df.head(5))

q=df.isnull().sum()
print(q)

# 逻辑处理

for x in df.index:
  if df.loc[x, "beer_servings"] > 120:
    df.loc[x, "beer_servings"] = 120
# print(df.head(5))

# beer_servings分组 查询total_litres_of_pure_alcohol数量
qq=df[df['beer_servings']<=120].groupby(by=['beer_servings'])['total_litres_of_pure_alcohol'].sum().reset_index()
# print(qq)


ff=df[(df['beer_servings']<=120)&(df['country']=='France')].groupby(by=['beer_servings'])['total_litres_of_pure_alcohol'].sum().reset_index()
# print(ff)


# lambda方法
ss=df.groupby(by=['beer_servings'])['total_litres_of_pure_alcohol'].sum().reset_index()


# 最大值最小值
print(df['total_litres_of_pure_alcohol'].max())
print(df['total_litres_of_pure_alcohol'].mode())
# # 选择成绩大于等于90的行，并只保留姓名和成绩两列
# ds = df.loc[df['beer_servings'] == 120, ['total_litres_of_pure_alcohol', 'continent']]
# print(ds)
# 按照指定列的值排序
# df.sort_values('beer_servings',ascending=False,inplace=True)
# print(df.head())

# cc=df.groupby('beer_servings').agg({'total_litres_of_pure_alcohol':'mean'})
# print(cc)
# 按照索引排序
# print(df.sort_index())


