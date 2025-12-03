# 더불어민주당 최고위원회의 모두발언 크롤러

## 개요
더불어민주당 홈페이지에서 "최고위원회의 모두발언" 게시글을 자동으로 크롤링하여 엑셀/CSV 파일로 저장하는 프로그램입니다.

## 설치 방법

### 1. 가상환경 설정
```bash
cd /mnt/e/HSSDI/party_speeches
python3 -m venv venv
source venv/bin/activate
```

### 2. 패키지 설치
```bash
pip install -r requirements.txt
```

## 사용 방법

### 간편 실행
```bash
./run.sh
```

### Python 스크립트에서 사용

```python
from minjoo_crawler import MinjooSpeechCrawler

crawler = MinjooSpeechCrawler()

# 방법 1: 페이지 수 기반 크롤링
crawler.crawl(max_pages=10)

# 방법 2: 날짜 범위 기반 크롤링
crawler.crawl(start_date='2025-01-01', end_date='2025-12-31')  # 2025년 전체
crawler.crawl(start_date='2025-11-01', end_date='2025-11-30')  # 2025년 11월만

# 엑셀로 저장
crawler.save_to_excel("result.xlsx")

# CSV로 저장
crawler.save_to_csv("result.csv")
```

## 결과 파일 컬럼 (12개)

| 컬럼명          | 설명                      | 추출 위치     |
|-----------------|---------------------------|---------------|
| title           | 게시글 제목               | 목록/상세     |
| category        | 카테고리                  | 상세 페이지   |
| writer          | 게시자                    | 상세 페이지   |
| view_count      | 조회수                    | 상세 페이지   |
| posted_date     | 게시일 (YYYY-MM-DD)       | 상세 페이지   |
| posted_time     | 게시시간 (HH:MM:SS)       | 상세 페이지   |
| event_datetime  | 일시 (본문에서 추출)      | 본문 파싱     |
| event_location  | 장소 (본문에서 추출)      | 본문 파싱     |
| content_length  | 본문 글자 수              | 계산          |
| content         | 본문 전체 텍스트          | 상세 페이지   |
| url             | 게시글 URL                | 목록 페이지   |
| crawled_at      | 크롤링 수행 시각          | 시스템        |

## 크롤링 방식

```
[목록 페이지]
     │
     │  1. sno=0, 20, 40, ... 으로 페이지네이션
     │  2. <time> 태그에서 날짜 추출하여 필터링
     │  3. "최고위원회의 모두발언" 포함된 게시글만 선택
     ▼
[상세 페이지]
     │
     │  1. 메타 정보 추출 (게시자, 조회수, 게시일시)
     │  2. 본문 추출 (텍스트 정리 포함)
     │  3. 본문에서 일시/장소 패턴 추출
     ▼
[엑셀/CSV 저장]
```

## 설정 변경

### 지연 시간 조정
서버 부하 방지를 위해 기본 지연 시간이 설정되어 있습니다:
- 목록 페이지 간: 1초
- 상세 페이지 간: 1.5초

## 파일 구조

```
party_speeches/
├── minjoo_crawler.py     # 메인 크롤러 코드
├── requirements.txt      # 의존성 패키지
├── run.sh                # 실행 스크립트
├── README.md             # 사용 설명서
├── Update_work.txt       # 작업 기록
└── venv/                 # 가상환경
```

## 주의사항

1. 웹사이트 이용약관을 준수하세요
2. 과도한 크롤링은 서버에 부담을 줄 수 있습니다
3. 일부 게시글은 원본 페이지에 본문이 없을 수 있습니다

## 문제 해결

### "본문 영역을 찾을 수 없습니다" 오류
- 웹사이트 HTML 구조가 변경되었을 수 있습니다
- `board-view__contents` 클래스명 확인 필요

### 중복 게시글 수집
- 페이지네이션 offset 값 확인 (sno=0, 20, 40, ...)

### 텍스트가 글자 단위로 분리됨
- `<span>` 태그가 많은 HTML 구조일 수 있음
- `_extract_clean_text()` 메서드에서 처리됨

### 본문이 0자 또는 매우 짧게 추출됨
- 본문이 `<p>` 태그가 아닌 `<div>` 태그로 구성된 경우
- `_extract_clean_text()` 메서드에서 3단계 폴백으로 처리:
  1. `<p>` 태그 추출 시도
  2. 결과가 짧으면 `<div>` 태그 추출
  3. 여전히 짧으면 전체 텍스트 추출
