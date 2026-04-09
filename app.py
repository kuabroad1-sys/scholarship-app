import streamlit as st
import pandas as pd
from io import BytesIO

# 웹 페이지 설정
st.set_page_config(page_title="장학 선발 시스템", layout="wide")

st.title("🎓 장학금 선발 자동화 시스템")
st.markdown("---")

# 1. 파일 업로드 섹션
st.sidebar.header("📂 데이터 파일 업로드")
student_file = st.sidebar.file_uploader("1. 학생 명단 (2.xlsx)", type=['xlsx'])
mapping_file = st.sidebar.file_uploader("2. 계열확인 (계열확인.xlsx)", type=['xlsx'])

# 2. 선발 기준 설정
st.sidebar.header("⚙️ 선발 기준 설정")
total_scholarships = st.sidebar.number_input("총 선발 인원", value=60, min_value=1)
full_limit = st.sidebar.number_input("100% 장학 인원", value=20, min_value=0)

if student_file and mapping_file:
    try:
        # 데이터 불러오기
        df_students = pd.read_excel(student_file)
        df_mapping = pd.read_excel(mapping_file).drop_duplicates()
        
        # 대학명 기준 계열 매칭
        df_all = pd.merge(df_students, df_mapping, on='대학', how='left')
        
        # 전처리
        df_all['국적'] = df_all['국적'].fillna('').str.strip()
        df_all['추천기관'] = df_all['추천기관'].fillna('').str.strip()
        df_all['생년월일'] = pd.to_datetime(df_all['생년월일'])

        # 실행 버튼
        if st.button("🚀 장학금 선발 정산 시작"):
            # 계열별 정원 배분
            dept_counts = df_all['계열'].value_counts(normalize=True)
            dept_quota = (dept_counts * total_scholarships).round().astype(int)

            # 필터링
            candidate_df = df_all[
                (df_all['국적'] != '대한민국') & 
                (df_all['포기전 최종학기 취득학점'] >= 12) & 
                (df_all['수강학기수'] < 8) & 
                (df_all['추천기관'].str.contains('국립국제교육원') == False)
            ].copy()

            # 정렬 기준 (평점 -> 학년 -> 학기수 -> 나이)
            sort_by = ['포기전 최종학기 평점평균', '학년', '수강학기수', '생년월일']
            asc = [False, False, False, True]

            # 계열별 선발
            final_list = []
            for dept, quota in dept_quota.items():
                dept_candidates = candidate_df[candidate_df['계열'] == dept]
                final_list.append(dept_candidates.sort_values(by=sort_by, ascending=asc).head(quota))
            
            # 통합 및 등급 부여
            selected_df = pd.concat(final_list).sort_values(by=sort_by, ascending=asc).reset_index(drop=True)
            selected_df['장학내용'] = '수업료 70%'
            selected_df.loc[0:full_limit-1, '장학내용'] = '수업료 100%'

            # 결과 화면 출력
            st.success(f"✅ 총 {len(selected_df)}명의 선발이 완료되었습니다!")
            st.dataframe(selected_df)

            # 엑셀 다운로드 파일 생성
            output = BytesIO()
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                selected_df.to_excel(writer, index=False)
            
            st.download_button(
                label="📥 최종 결과 엑셀 다운로드",
                data=output.getvalue(),
                file_name="최종_장학선발_결과.xlsx",
                mime="application/vnd.ms-excel"
            )

    except Exception as e:
        st.error(f"오류가 발생했습니다: {e}")
else:
    st.info("왼쪽 사이드바에서 두 개의 엑셀 파일을 모두 업로드해주세요.")