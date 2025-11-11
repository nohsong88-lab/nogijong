import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import folium_static

# --- 1. 앱 설정 및 제목 ---
st.set_page_config(layout="wide")
st.title("🏞️ 국가지질공원 지질명소 지도")
st.markdown("공공데이터포털에서 다운로드한 **국가지질공원 지질명소** 데이터를 기반으로 지도에 위치를 표시합니다.")

# --- 2. 데이터 로딩 (CSV 파일 경로를 지정해 주세요) ---
# 예시: 'geopark_data.csv' 파일을 사용한다고 가정합니다.
DATA_URL = 'geopark_data.csv' 

@st.cache_data # 데이터 로딩 성능 최적화를 위한 캐싱
def load_data(url):
    try:
        # 파일 인코딩에 따라 'utf-8' 또는 'cp949' 등을 사용해야 할 수 있습니다.
        df = pd.read_csv(url, encoding='utf-8') 
        
        # 필수로 필요한 열 이름 (공공데이터포털 파일 기준 예시)
        required_columns = ['지질공원명', '지질명소명', '위도', '경도']
        for col in required_columns:
            if col not in df.columns:
                st.error(f"⚠️ 데이터 파일에 필수 열인 '{col}'이(가) 없습니다. 공공데이터 포맷을 확인해 주세요.")
                return pd.DataFrame() # 빈 데이터프레임 반환

        # 위도/경도 데이터 타입 확인 및 숫자형으로 변환 (오류 방지)
        df['위도'] = pd.to_numeric(df['위도'], errors='coerce')
        df['경도'] = pd.to_numeric(df['경도'], errors='coerce')
        df.dropna(subset=['위도', '경도'], inplace=True) # 위도/경도가 없는 행 제거

        return df
    except FileNotFoundError:
        st.error(f"❌ '{DATA_URL}' 파일을 찾을 수 없습니다. 파일 경로를 확인하거나, 데이터를 프로젝트 폴더에 넣어주세요.")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"데이터 로딩 중 오류 발생: {e}")
        return pd.DataFrame()

data = load_data(DATA_URL)

if not data.empty:
    st.sidebar.header("🗺️ 지도 옵션")

    # --- 3. 사이드바 필터링 및 옵션 설정 ---
    
    # 3.1. 지질공원 선택 필터
    park_list = ['전체'] + sorted(data['지질공원명'].unique().tolist())
    selected_park = st.sidebar.selectbox(
        "**지질공원 선택**:",
        park_list
    )

    if selected_park != '전체':
        filtered_data = data[data['지질공원명'] == selected_park]
    else:
        filtered_data = data

    st.sidebar.write(f"**표시 명소 개수**: {len(filtered_data)}개")

    # 3.2. 데이터 미리보기
    if st.checkbox('데이터 테이블 보기', False):
        st.subheader(f"{selected_park} 지질명소 데이터 ({len(filtered_data)}개)")
        st.dataframe(filtered_data)

    # --- 4. Folium 지도 생성 및 마커 표시 ---
    
    if not filtered_data.empty:
        # 지도의 중앙 위치 설정 (전체 데이터의 평균 위도/경도 또는 특정 중심점)
        if selected_park == '전체':
            center_lat, center_lon = 36.3, 127.8 # 대한민국 중심 근처
            zoom_level = 7
        else:
            center_lat = filtered_data['위도'].mean()
            center_lon = filtered_data['경도'].mean()
            zoom_level = 10 # 선택된 공원에 맞게 확대
            
        m = folium.Map(
            location=[center_lat, center_lon], 
            zoom_start=zoom_level,
            tiles="cartodbpositron" # 지도 스타일 변경
        )

        # MarkerCluster를 사용하여 마커가 많을 때 묶어서 표시
        marker_cluster = MarkerCluster().add_to(m)

        for idx, row in filtered_data.iterrows():
            # 팝업에 표시될 HTML 내용
            popup_html = f"""
            **{row['지질명소명']}**<br>
            <hr style='margin: 4px 0;'>
            지질공원: {row['지질공원명']}<br>
            위도: {row['위도']:.4f}, 경도: {row['경도']:.4f}
            """
            
            # 마커 추가
            folium.Marker(
                location=[row['위도'], row['경도']],
                popup=folium.Popup(popup_html, max_width=300),
                tooltip=row['지질명소명'],
                icon=folium.Icon(color='darkblue', icon='fa-map-marker', prefix='fa')
            ).add_to(marker_cluster)

        # Streamlit에 Folium 지도 표시
        st.subheader(f"📍 {selected_park} 지질명소 위치")
        folium_static(m, width=1200, height=700) # 지도의 크기 설정
    else:
        st.warning(f"선택하신 **{selected_park}**에는 표시할 지질명소 데이터가 없습니다.")

# --- 5. 앱 실행 안내 ---
st.sidebar.markdown("""
---
**앱 실행 방법**
1. `streamlit` 및 관련 라이브러리 설치
2. 데이터를 `geopark_data.csv`로 저장
3. 터미널에서 `streamlit run app.py` 실행
""")
