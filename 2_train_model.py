import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

# 데이터 불러오기 (빈 값/손상된 행 제거)
data = pd.read_csv("sign_data.csv", header=None).dropna()

# 마지막 열을 정수형 라벨(y)로, 나머지를 좌표(X)로 분리
X = data.iloc[:, :-1].values
y = data.iloc[:, -1].astype(int).values

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

model = KNeighborsClassifier(n_neighbors=5)
model.fit(X_train, y_train)

print(f"학습 완료! 정확도: {model.score(X_test, y_test) * 100:.2f}%")
joblib.dump(model, "sign_model.pkl")
print("sign_model.pkl 저장 완료")