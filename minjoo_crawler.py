#!/usr/bin/env python3
"""
더불어민주당 최고위원회의 모두발언 크롤러
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import time
import re
from urllib.parse import urljoin

class MinjooSpeechCrawler:
    def __init__(self):
        self.base_url = "https://theminjoo.kr/main/sub/news/"
        self.list_url = "https://theminjoo.kr/main/sub/news/list.php?brd=230&cate=106"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        self.session = requests.Session()
        self.results = []
        
    def get_article_links(self, max_pages=1, start_date=None, end_date=None):
        """목록 페이지에서 최고위원회의 모두발언 게시글 링크 추출

        Args:
            max_pages: 최대 크롤링 페이지 수 (날짜 범위 미지정 시 사용)
            start_date: 시작 날짜 (YYYY-MM-DD 형식 문자열 또는 datetime)
            end_date: 종료 날짜 (YYYY-MM-DD 형식 문자열 또는 datetime)
        """
        articles = []

        # 날짜 범위 파싱
        if start_date and isinstance(start_date, str):
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        if end_date and isinstance(end_date, str):
            end_date = datetime.strptime(end_date, '%Y-%m-%d')

        use_date_range = start_date is not None and end_date is not None
        page = 0
        should_continue = True

        while should_continue:
            try:
                # 페이지 번호는 sno 파라미터로 조정 (0, 20, 40, ... - 20개씩 offset)
                offset = page * 20
                url = f"https://theminjoo.kr/main/sub/news/list.php?brd=230&cate=106&sno={offset}"
                print(f"\n📄 목록 페이지 {page+1} 크롤링 중...")

                response = self.session.get(url, headers=self.headers)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, 'lxml')

                # 게시글 아이템 찾기
                board_items = soup.find_all('div', class_='board-item')

                if not board_items:
                    print("  ⚠ 더 이상 게시글이 없습니다.")
                    break

                found_in_page = 0
                oldest_date_in_page = None

                for item in board_items:
                    # 링크와 제목 추출
                    link = item.find('a', href=re.compile(r'view\.php'))
                    if not link:
                        continue

                    title = link.get_text(strip=True)
                    href = link.get('href')

                    # 날짜 추출
                    time_elem = item.find('time')
                    article_date = None
                    if time_elem:
                        date_text = time_elem.get_text(strip=True)
                        try:
                            article_date = datetime.strptime(date_text, '%Y-%m-%d')
                            if oldest_date_in_page is None or article_date < oldest_date_in_page:
                                oldest_date_in_page = article_date
                        except ValueError:
                            pass

                    # "최고위원회의 모두발언"이 제목에 포함된 경우만 추출
                    if '최고위원회의 모두발언' in title:
                        # 날짜 범위 필터링
                        if use_date_range and article_date:
                            if article_date < start_date:
                                # 시작 날짜보다 이전이면 건너뜀
                                continue
                            if article_date > end_date:
                                # 종료 날짜보다 이후면 건너뜀
                                continue

                        # 상대 경로를 절대 경로로 변환
                        full_url = urljoin(self.base_url, href)
                        articles.append({
                            'title': title,
                            'url': full_url,
                            'list_date': date_text if time_elem else ''
                        })
                        found_in_page += 1
                        date_info = f" ({date_text})" if time_elem else ""
                        print(f"  ✓ 발견: {title}{date_info}")

                # 날짜 범위 모드: 가장 오래된 게시글이 시작 날짜보다 이전이면 종료
                if use_date_range:
                    if oldest_date_in_page and oldest_date_in_page < start_date:
                        print(f"  ℹ 시작 날짜({start_date.strftime('%Y-%m-%d')})에 도달했습니다.")
                        should_continue = False
                    else:
                        page += 1
                else:
                    # 페이지 수 모드
                    page += 1
                    if page >= max_pages:
                        should_continue = False

                time.sleep(1)  # 서버 부하 방지

            except Exception as e:
                print(f"❌ 목록 페이지 {page+1} 크롤링 실패: {e}")
                should_continue = False

        return articles
    
    def extract_article_content(self, url, title):
        """개별 게시글에서 본문 텍스트 및 메타데이터 추출"""
        try:
            print(f"\n📖 본문 크롤링: {title}")

            response = self.session.get(url, headers=self.headers)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'lxml')

            # 본문 영역 찾기
            content_div = soup.find('div', class_='board-view__contents')

            if not content_div:
                print(f"  ⚠ 본문 영역을 찾을 수 없습니다")
                return None

            # 메타 정보 추출
            meta_data = self._extract_meta_info(soup)

            # 텍스트 추출 및 정리 (span 태그가 많은 경우 대응)
            text_content = self._extract_clean_text(content_div)

            # 본문에서 일시/장소 추출
            event_info = self._extract_event_info(text_content)

            print(f"  ✓ 본문 추출 완료 (길이: {len(text_content)} 자)")

            return {
                'title': title,
                'category': meta_data.get('category', ''),
                'writer': meta_data.get('writer', ''),
                'view_count': meta_data.get('view_count', 0),
                'posted_date': meta_data.get('posted_date', ''),
                'posted_time': meta_data.get('posted_time', ''),
                'event_datetime': event_info.get('datetime', ''),
                'event_location': event_info.get('location', ''),
                'content_length': len(text_content),
                'content': text_content,
                'url': url,
                'crawled_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

        except Exception as e:
            print(f"  ❌ 본문 크롤링 실패: {e}")
            return None

    def _extract_meta_info(self, soup):
        """상세 페이지에서 메타 정보 추출"""
        meta = {}

        # 카테고리
        category_elem = soup.find('p', class_='board-view__category')
        if category_elem:
            meta['category'] = category_elem.get_text(strip=True)

        # 메타 정보 리스트 (게시자, 조회수, 게시일)
        meta_list = soup.find('ul', class_='board-view__meta')
        if meta_list:
            # 게시자
            writer_elem = meta_list.find('li', class_='writer')
            if writer_elem:
                writer_text = writer_elem.get_text(strip=True)
                meta['writer'] = writer_text.replace('게시자 :', '').replace('게시자:', '').strip()

            # 조회수
            view_elem = meta_list.find('li', class_='view')
            if view_elem:
                view_text = view_elem.get_text(strip=True)
                view_match = re.search(r'(\d+)', view_text)
                if view_match:
                    meta['view_count'] = int(view_match.group(1))

            # 게시일
            date_elem = meta_list.find('li', class_='date')
            if date_elem:
                date_text = date_elem.get_text(strip=True)
                # "게시일 : 2025-12-01 11:21:23" 형식에서 날짜와 시간 분리
                datetime_match = re.search(r'(\d{4}-\d{2}-\d{2})\s*(\d{2}:\d{2}:\d{2})?', date_text)
                if datetime_match:
                    meta['posted_date'] = datetime_match.group(1)
                    meta['posted_time'] = datetime_match.group(2) if datetime_match.group(2) else ''

        return meta

    def _extract_event_info(self, content):
        """본문에서 일시 및 장소 정보 추출"""
        info = {}

        # 일시 추출 (□ 일시 : ... 패턴)
        datetime_match = re.search(r'□\s*일시\s*[:：]\s*(.+?)(?=□|$|\n\n)', content, re.DOTALL)
        if datetime_match:
            info['datetime'] = datetime_match.group(1).strip()

        # 장소 추출 (□ 장소 : ... 패턴)
        location_match = re.search(r'□\s*장소\s*[:：]\s*(.+?)(?=□|$|\n\n|■)', content, re.DOTALL)
        if location_match:
            info['location'] = location_match.group(1).strip()

        return info

    def _extract_clean_text(self, content_div):
        """HTML에서 텍스트를 깔끔하게 추출 (span/div 태그가 많은 경우 대응)"""
        # 원본 HTML 복사 (br 변환 전)
        from copy import copy
        content_copy = copy(content_div)

        # <br> 태그를 줄바꿈으로 변환
        for br in content_copy.find_all('br'):
            br.replace_with('\n')

        text_content = ''

        # 방법 1: <p> 태그로 추출 시도
        paragraphs = content_copy.find_all('p')
        if paragraphs:
            lines = []
            for p in paragraphs:
                p_text = p.get_text(separator='', strip=False)
                p_text = re.sub(r'[ \t]+', ' ', p_text)
                p_text = p_text.strip()
                if p_text:
                    lines.append(p_text)
            text_content = '\n\n'.join(lines)

        # 방법 2: <p> 태그 결과가 너무 짧으면 직계 <div> 태그로 추출 시도
        if len(text_content) < 100:
            # content_div 바로 아래의 div 태그들만 선택 (recursive=False)
            divs = content_copy.find_all('div', recursive=False)
            if divs:
                lines = []
                for div in divs:
                    div_text = div.get_text(separator='', strip=False)
                    div_text = re.sub(r'[ \t]+', ' ', div_text)
                    div_text = div_text.strip()
                    if div_text:
                        lines.append(div_text)
                div_content = '\n\n'.join(lines)
                if len(div_content) > len(text_content):
                    text_content = div_content

        # 방법 3: 여전히 짧으면 전체 텍스트 추출
        if len(text_content) < 100:
            full_text = content_copy.get_text(separator='\n', strip=False)
            full_text = re.sub(r'[ \t]+', ' ', full_text)
            if len(full_text) > len(text_content):
                text_content = full_text

        # 여러 줄바꿈을 두 개로 통일
        text_content = re.sub(r'\n{3,}', '\n\n', text_content)

        # 앞뒤 공백 제거
        text_content = text_content.strip()

        return text_content
    
    def crawl(self, max_pages=5, start_date=None, end_date=None):
        """전체 크롤링 프로세스 실행

        Args:
            max_pages: 최대 크롤링 페이지 수 (날짜 범위 미지정 시 사용)
            start_date: 시작 날짜 (YYYY-MM-DD 형식, 예: '2025-01-01')
            end_date: 종료 날짜 (YYYY-MM-DD 형식, 예: '2025-12-31')

        Examples:
            # 페이지 수 기반 크롤링
            crawler.crawl(max_pages=10)

            # 날짜 범위 기반 크롤링 (2025년 전체)
            crawler.crawl(start_date='2025-01-01', end_date='2025-12-31')

            # 특정 월만 크롤링 (2025년 11월)
            crawler.crawl(start_date='2025-11-01', end_date='2025-11-30')
        """
        print("="*60)
        print("🚀 더불어민주당 최고위원회의 모두발언 크롤러 시작")
        print("="*60)

        # 크롤링 모드 안내
        if start_date and end_date:
            print(f"📅 날짜 범위: {start_date} ~ {end_date}")
        else:
            print(f"📄 페이지 수: 최대 {max_pages}페이지")

        # 1. 게시글 링크 수집
        print("\n[1단계] 게시글 링크 수집")
        articles = self.get_article_links(max_pages, start_date, end_date)
        print(f"\n✅ 총 {len(articles)}개의 최고위원회의 모두발언 발견")
        
        if not articles:
            print("❌ 크롤링할 게시글이 없습니다.")
            return
        
        # 2. 각 게시글 본문 크롤링
        print("\n[2단계] 본문 크롤링")
        for i, article in enumerate(articles, 1):
            print(f"\n진행률: {i}/{len(articles)}")
            content_data = self.extract_article_content(article['url'], article['title'])
            
            if content_data:
                self.results.append(content_data)
            
            time.sleep(1.5)  # 서버 부하 방지
        
        print(f"\n✅ 크롤링 완료: {len(self.results)}개 성공")
        
    def save_to_excel(self, filename=None):
        """결과를 엑셀 파일로 저장"""
        if not self.results:
            print("❌ 저장할 데이터가 없습니다.")
            return
        
        if filename is None:
            filename = f"minjoo_speeches_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        df = pd.DataFrame(self.results)

        # 엑셀 저장 (열 순서 조정)
        column_order = [
            'title',           # 제목
            'category',        # 카테고리
            'writer',          # 게시자
            'view_count',      # 조회수
            'posted_date',     # 게시일
            'posted_time',     # 게시시간
            'event_datetime',  # 일시 (본문에서 추출)
            'event_location',  # 장소 (본문에서 추출)
            'content_length',  # 본문 길이
            'content',         # 본문
            'url',             # URL
            'crawled_at'       # 크롤링 시각
        ]
        df = df[column_order]
        
        df.to_excel(filename, index=False, engine='openpyxl')
        print(f"\n💾 저장 완료: {filename}")
        print(f"   - 총 {len(df)}개 게시글")
        print(f"   - 평균 본문 길이: {df['content_length'].mean():.0f} 자")
        
        return filename
    
    def save_to_csv(self, filename=None):
        """결과를 CSV 파일로 저장"""
        if not self.results:
            print("❌ 저장할 데이터가 없습니다.")
            return
        
        if filename is None:
            filename = f"minjoo_speeches_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        df = pd.DataFrame(self.results)
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\n💾 CSV 저장 완료: {filename}")
        
        return filename


def main():
    """메인 실행 함수"""
    # 크롤러 인스턴스 생성
    crawler = MinjooSpeechCrawler()

    # ===== 크롤링 방법 선택 =====

    # 방법 1: 페이지 수 기반 크롤링 (기본)
    crawler.crawl(max_pages=5)

    # 방법 2: 날짜 범위 기반 크롤링 (주석 해제하여 사용)
    # 2025년 전체
    # crawler.crawl(start_date='2025-01-01', end_date='2025-12-31')

    # 2025년 11월만
    # crawler.crawl(start_date='2025-11-01', end_date='2025-11-30')

    # 2024년 하반기
    # crawler.crawl(start_date='2024-07-01', end_date='2024-12-31')

    # 엑셀 파일로 저장
    crawler.save_to_excel()

    # CSV 파일도 저장하고 싶다면 주석 해제
    # crawler.save_to_csv()

    print("\n" + "="*60)
    print("✨ 크롤링 작업 완료!")
    print("="*60)


if __name__ == "__main__":
    main()
