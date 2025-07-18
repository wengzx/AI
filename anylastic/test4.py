# -*- coding: utf-8 -*-
"""
跨境电商数据分析项目
环境要求：Python 3.6+，需要以下库：
pip install pandas numpy matplotlib seaborn scikit-learn
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, mean_squared_error
from sklearn.preprocessing import LabelEncoder

# ==================== 1.生成模拟数据 ====================
np.random.seed(42)  # 确保可重复性

# 生成1000条模拟订单数据
data = {
    'order_id': range(1000),
    'country': np.random.choice(['USA', 'UK', 'Germany', 'France', 'China'], 1000),
    'product_category': np.random.choice(['Electronics', 'Clothing', 'Home', 'Beauty', 'Sports'], 1000),
    'sales_usd': np.random.normal(150, 50, 1000).round(2),
    'customer_age': np.random.randint(18, 65, 1000),
    'review_rating': np.random.randint(1, 6, 1000),
    'shipping_days': np.random.randint(3, 21, 1000),
    'returned': np.random.choice([0, 1], 1000, p=[0.85, 0.15])
}

df = pd.DataFrame(data)

# ==================== 2.数据清洗 ====================
# 处理异常值
df['sales_usd'] = df['sales_usd'].apply(lambda x: 10 if x < 0 else x)
df['shipping_days'] = df['shipping_days'].apply(lambda x: 20 if x > 20 else x)

# 检查缺失值
print("缺失值统计：")
print(df.isnull().sum())

# ==================== 3.探索性分析 ====================
# 基本统计
print("\n基本统计信息：")
print(df.describe())

# 国家分布可视化
plt.figure(figsize=(10,6))
df['country'].value_counts().plot.pie(autopct='%1.1f%%')
plt.title('Country Distribution')
plt.ylabel('')
plt.show()

# 销售额分布
plt.figure(figsize=(10,6))
sns.histplot(df['sales_usd'], bins=20, kde=True)
plt.title('Sales Distribution')
plt.show()

# 各品类平均销售额
plt.figure(figsize=(10,6))
sns.barplot(x='product_category', y='sales_usd', data=df, estimator=np.mean)
plt.title('Average Sales by Category')
plt.xticks(rotation=45)
plt.show()

# ==================== 4.特征工程 ====================
# 编码分类变量
le = LabelEncoder()
df['country_encoded'] = le.fit_transform(df['country'])
df['category_encoded'] = le.fit_transform(df['product_category'])

# 创建特征集和目标变量
X = df[['country_encoded', 'category_encoded', 'customer_age', 'shipping_days']]
y_reg = df['sales_usd']  # 回归目标
y_clf = df['returned']   # 分类目标

# ==================== 5.机器学习模型 ====================
# 回归模型：预测销售额
X_train, X_test, y_train, y_test = train_test_split(X, y_reg, test_size=0.2)
lr = LinearRegression()
lr.fit(X_train, y_train)
preds = lr.predict(X_test)
print(f"\nSales Prediction MSE: {mean_squared_error(y_test, preds):.2f}")

# 分类模型：预测退货
X_train, X_test, y_train, y_test = train_test_split(X, y_clf, test_size=0.2)
rf = RandomForestClassifier()
rf.fit(X_train, y_train)
preds = rf.predict(X_test)
print(f"Return Prediction Accuracy: {accuracy_score(y_test, preds):.2f}")

# 特征重要性
plt.figure(figsize=(10,6))
sns.barplot(x=rf.feature_importances_, y=X.columns)
plt.title('Feature Importance for Return Prediction')
plt.show()

# ==================== 6.高级分析 ====================
# 各国家运输时间分析
plt.figure(figsize=(10,6))
sns.boxplot(x='country', y='shipping_days', data=df)
plt.title('Shipping Days by Country')
plt.show()

# 评分与销售额关系
plt.figure(figsize=(10,6))
sns.scatterplot(x='review_rating', y='sales_usd', data=df)
plt.title('Sales vs. Review Rating')
plt.show()

# 保存处理后的数据
df.to_csv('processed_ecommerce_data.csv', index=False)
