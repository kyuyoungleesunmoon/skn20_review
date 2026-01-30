"""
PDF to Markdown 변환 스크립트
AI Agent가 분석하기 좋은 구조화된 Markdown 파일로 변환합니다.
"""
import os
import sys
from pathlib import Path

# 필요한 라이브러리 임포트 (설치 필요시 안내)
try:
    import pymupdf  # PyMuPDF
except ImportError:
    print("PyMuPDF 설치 필요: pip install pymupdf")
    sys.exit(1)

try:
    import pdfplumber
except ImportError:
    print("pdfplumber 설치 필요: pip install pdfplumber")
    sys.exit(1)


def extract_text_with_pymupdf(pdf_path: Path) -> str:
    """PyMuPDF를 사용하여 PDF에서 텍스트 추출"""
    doc = pymupdf.open(pdf_path)
    full_text = []
    
    for page_num, page in enumerate(doc, 1):
        page_text = page.get_text("text")
        if page_text.strip():
            full_text.append(f"\n<!-- 페이지 {page_num} -->\n")
            full_text.append(page_text)
    
    doc.close()
    return "\n".join(full_text)


def extract_tables_with_pdfplumber(pdf_path: Path) -> list:
    """pdfplumber를 사용하여 PDF에서 테이블 추출"""
    tables = []
    
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, 1):
            page_tables = page.extract_tables()
            for table_idx, table in enumerate(page_tables, 1):
                if table:
                    tables.append({
                        "page": page_num,
                        "table_num": table_idx,
                        "data": table
                    })
    
    return tables


def table_to_markdown(table_data: list) -> str:
    """테이블 데이터를 Markdown 표로 변환"""
    if not table_data or len(table_data) == 0:
        return ""
    
    # 빈 셀 처리 및 정리
    cleaned_table = []
    for row in table_data:
        if row:
            cleaned_row = [str(cell).strip() if cell else "" for cell in row]
            cleaned_table.append(cleaned_row)
    
    if not cleaned_table:
        return ""
    
    # 열 수 통일
    max_cols = max(len(row) for row in cleaned_table)
    for row in cleaned_table:
        while len(row) < max_cols:
            row.append("")
    
    # Markdown 테이블 생성
    md_lines = []
    
    # 헤더 행
    header = cleaned_table[0]
    md_lines.append("| " + " | ".join(header) + " |")
    
    # 구분선
    md_lines.append("| " + " | ".join(["---"] * len(header)) + " |")
    
    # 데이터 행
    for row in cleaned_table[1:]:
        # 줄바꿈 문자를 공백으로 변환
        row = [cell.replace("\n", " ").replace("\r", "") for cell in row]
        md_lines.append("| " + " | ".join(row) + " |")
    
    return "\n".join(md_lines)


def clean_text(text: str) -> str:
    """텍스트 정리 및 정규화"""
    # 과도한 공백 제거
    lines = text.split("\n")
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if line:
            cleaned_lines.append(line)
        elif cleaned_lines and cleaned_lines[-1] != "":
            cleaned_lines.append("")  # 단락 구분을 위한 빈 줄 유지
    
    return "\n".join(cleaned_lines)


def structure_content(text: str, pdf_name: str) -> str:
    """
    추출된 텍스트를 AI Agent가 분석하기 좋은 구조로 정리
    Key:Value 형태의 구조화된 포맷 사용
    """
    # 문서 유형 감지
    doc_type = ""
    if "기획서" in pdf_name:
        doc_type = "프로젝트 기획서"
    elif "요구사항" in pdf_name:
        doc_type = "요구사항 정의서"
    elif "데이터베이스" in pdf_name:
        doc_type = "데이터베이스 설계문서"
    elif "수집" in pdf_name:
        doc_type = "수집 데이터"
    elif "조회" in pdf_name:
        doc_type = "데이터 조회 프로그램"
    
    # 팀 번호 추출
    team_num = ""
    if "_2팀" in pdf_name:
        team_num = "2팀"
    elif "_3팀" in pdf_name:
        team_num = "3팀"
    elif "_5팀" in pdf_name:
        team_num = "5팀"
    elif "_6팀" in pdf_name:
        team_num = "6팀"
    
    return f"""---
문서유형: {doc_type}
팀: {team_num}
원본파일: {pdf_name}
---

{text}
"""


def convert_pdf_to_markdown(pdf_path: Path, output_dir: Path) -> Path:
    """PDF를 Markdown으로 변환"""
    pdf_name = pdf_path.stem
    
    print(f"  📄 변환 중: {pdf_name}")
    
    # 텍스트 추출
    print(f"     - 텍스트 추출...")
    text_content = extract_text_with_pymupdf(pdf_path)
    
    # 테이블 추출
    print(f"     - 테이블 추출...")
    tables = extract_tables_with_pdfplumber(pdf_path)
    
    # Markdown 문서 구성
    md_content = []
    
    # 메타데이터 헤더
    md_content.append(f"# {pdf_name}\n")
    
    # 본문 텍스트
    if text_content.strip():
        cleaned = clean_text(text_content)
        structured = structure_content(cleaned, pdf_path.name)
        md_content.append(structured)
    
    # 추출된 테이블
    if tables:
        md_content.append("\n---\n## 📊 추출된 테이블\n")
        for table_info in tables:
            md_content.append(f"\n### 테이블 (페이지 {table_info['page']}, #{table_info['table_num']})\n")
            table_md = table_to_markdown(table_info['data'])
            if table_md:
                md_content.append(table_md)
                md_content.append("")
    
    # 출력 파일 경로
    output_file = output_dir / f"{pdf_name}.md"
    
    # Markdown 파일 저장
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(md_content))
    
    print(f"     ✅ 저장 완료: {output_file.name}")
    return output_file


def process_team_folder(team_folder: Path) -> list:
    """팀 폴더 내 모든 PDF 변환"""
    pdf_files = list(team_folder.glob("*.pdf"))
    
    if not pdf_files:
        print(f"  ⚠️ PDF 파일 없음: {team_folder.name}")
        return []
    
    # 출력 디렉토리: 같은 폴더에 markdown 서브폴더 생성
    output_dir = team_folder / "markdown"
    output_dir.mkdir(exist_ok=True)
    
    converted_files = []
    for pdf_file in pdf_files:
        try:
            output_file = convert_pdf_to_markdown(pdf_file, output_dir)
            converted_files.append(output_file)
        except Exception as e:
            print(f"  ❌ 오류 발생 ({pdf_file.name}): {e}")
    
    return converted_files


def main():
    """메인 실행 함수"""
    base_dir = Path(r"c:\11.skn20_산순출평가")
    
    print("=" * 60)
    print("📚 PDF → Markdown 변환 시작")
    print("=" * 60)
    
    # 팀 폴더 목록
    team_folders = [
        d for d in base_dir.iterdir() 
        if d.is_dir() and d.name.startswith(("2팀", "3팀", "5팀", "6팀"))
    ]
    
    total_converted = 0
    
    for team_folder in sorted(team_folders):
        print(f"\n📁 {team_folder.name}")
        print("-" * 50)
        converted = process_team_folder(team_folder)
        total_converted += len(converted)
    
    print("\n" + "=" * 60)
    print(f"✅ 변환 완료! 총 {total_converted}개 파일 생성")
    print("=" * 60)


if __name__ == "__main__":
    main()
