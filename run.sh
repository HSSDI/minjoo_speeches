#!/bin/bash
# 더불어민주당 최고위원회의 모두발언 크롤러 실행 스크립트

echo "================================"
echo "민주당 모두발언 크롤러"
echo "================================"
echo ""

# 가상환경이 없으면 생성
if [ ! -d "venv" ]; then
    echo "가상환경을 생성합니다..."
    python3 -m venv venv
    echo "✓ 가상환경 생성 완료"
    echo ""
fi

# 가상환경 활성화
echo "가상환경을 활성화합니다..."
source venv/bin/activate

# 패키지 설치 확인
if [ ! -f "venv/.packages_installed" ]; then
    echo "필요한 패키지를 설치합니다..."
    pip install -r requirements.txt
    touch venv/.packages_installed
    echo "✓ 패키지 설치 완료"
    echo ""
fi

# 크롤러 실행
echo "크롤러를 실행합니다..."
echo ""
python minjoo_crawler.py

echo ""
echo "================================"
echo "작업 완료!"
echo "================================"
