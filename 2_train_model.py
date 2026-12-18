import pandas as pd # CSV 파일 읽기 및 표 형태(DataFrame) 데이터 처리를 위한 라이브러리
import joblib # 학습된 모델을 파일(.pkl)로 저장하거나 불러오기 위한 라이브러리
from sklearn.model_selection import train_test_split # 데이터를 학습용과 테스트용으로 나누는 함수
from sklearn.neighbors import KNeighborsClassifier # K-최근접 이웃(KNN) 분류 모델 클래스

# 1. 데이터 불러오기 (빈 값/손상된 행 제거)
data = pd.read_csv("sign_data.csv", header=None).dropna()

# 2. 마지막 열을 정수형 라벨(y)로, 나머지를 좌표(X)로 분리
X = data.iloc[:, :-1].values # 모든 행(:), 마지막 열을 제외한 손 좌표 126개(:-1)를 NumPy 배열로 추출
y = data.iloc[:, -1].astype(int).values # 모든 행(:), 마지막 열(-1)의 라벨을 정수형(0, 1, 2) 배열로 추출

# 3. 학습용(80%)과 테스트용(20%) 데이터 분할
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, # 전체 데이터의 20%를 평가(테스트)용으로 분리
    random_state=42 # 섞는 시드를 고정해 다시 실행해도 같은 분할 결과를 재현
)

# 4. KNN 모델 생성 및 학습
model = KNeighborsClassifier(n_neighbors=5) # 가장 가까운 이웃 5개(k=5)의 다수결로 분류하는 모델 생성
model.fit(X_train, y_train) # 학습용 좌표(X_train)와 라벨(y_train) 데이터를 모델에 저장(학습)

# 5. 모델 평가 및 정확도 출력
# model.score(): 테스트 데이터(X_test)를 예측해 실제 정답(y_test)과 일치하는 비율(0~1) 반환
print(f"학습 완료! 정확도: {model.score(X_test, y_test) * 100:.2f}%") # 백분율(%) 소수점 둘째 자리까지 표시

# 6. 학습된 모델 파일 저장 (실시간 수어 인식 코드에서 불러와 재사용)
joblib.dump(model, "sign_model.pkl")
print("sign_model.pkl 저장 완료")
