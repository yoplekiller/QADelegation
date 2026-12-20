# 화면 사전 — OMIP

정상 빌드를 한 번 순회하며 기록한 화면별 글자와 조작 요소다. 숫자는 #으로 가렸다.
조작 대상 지정 예: 버튼 {"role":"button","name":"<이름>"}, 입력칸 {"placeholder":"<안내 문구>"} 또는 {"css":"input#<id>"}, 글자 {"text":"<글자>"}.

## 홈 화면

화면 글자:

```
오늘 날씨에 맞춰 입어볼까요?
밖에 있는 시간과 체감 성향을 알려주세요.
서울 · 맑음
· #월 ##일
Weather data by Open-Meteo.com
어디로 나가나요?
📍 현재 위치 사용
지역 검색
선택된 지역: 서울 (기본값, 검색해서 바꿀 수 있어요)
밖에 있는 시간
오전 #:##
→
오후 #:##
나는 날씨를 이렇게 느껴요
추위 많이 탐
보통
더위 많이 탐
추천받기
```

조작 요소:

- a "Weather data by Open-Meteo.com"
- button "📍 현재 위치 사용"
- button "지역 검색"
- 입력칸 input placeholder="동/구/시 이름으로 검색 (예: 분당구)"
- button "외출 시간, 현재 오전 #:##"
- button "귀가 시간, 현재 오후 #:##"
- button "추위 많이 탐"
- button "보통"
- button "더위 많이 탐"
- button "추천받기"

## 추천 결과 화면

화면 글자:

```
오늘의 추천 옷차림
흐림 · 평균 ##℃
상의
반팔
하의
반바지 또는 얇은 긴바지
출발 시
##:##
흐림
##℃
최고 기온
##:##
흐림
##℃
귀가 시
##:##
흐림
##℃
Weather data by Open-Meteo.com
외출 환경
외출시간 전체 기준
자외선 최대 # · 낮음
대기질 좋음
초미세먼지 최대 # · 미세먼지 최대 ##
Air quality data: Open-Meteo · CAMS
오늘 추천, 어땠나요?
추웠어요
딱 좋았어요
더웠어요
다시 입력하기
```

조작 요소:

- a "Weather data by Open-Meteo.com"
- a "Air quality data: Open-Meteo · CAMS"
- button "추웠어요"
- button "딱 좋았어요"
- button "더웠어요"
- button "다시 입력하기"

## 지역 검색 모드 홈 화면

화면 글자:

```
오늘 날씨에 맞춰 입어볼까요?
밖에 있는 시간과 체감 성향을 알려주세요.
서울 · 맑음
· #월 ##일
Weather data by Open-Meteo.com
어디로 나가나요?
📍 현재 위치 사용
지역 검색
선택된 지역: 서울 (기본값, 검색해서 바꿀 수 있어요)
밖에 있는 시간
오전 #:##
→
오후 #:##
나는 날씨를 이렇게 느껴요
추위 많이 탐
보통
더위 많이 탐
추천받기
```

조작 요소:

- a "Weather data by Open-Meteo.com"
- button "📍 현재 위치 사용"
- button "지역 검색"
- 입력칸 input placeholder="동/구/시 이름으로 검색 (예: 분당구)"
- button "외출 시간, 현재 오전 #:##"
- button "귀가 시간, 현재 오후 #:##"
- button "추위 많이 탐"
- button "보통"
- button "더위 많이 탐"
- button "추천받기"
