// Pixel Field 설정
// 바꾼 뒤에는 README의 "다시 실행" 명령을 쓰거나, 로그아웃했다 다시 로그인하세요.
window.PF_CONFIG = {
  city: '포항',     // 'auto' = 노트북 위치로 자동. 직접 정하려면 도시 이름(서울, 부산, Tokyo …) 또는 '37.56,126.97' 같은 위도,경도
  units: 0,         // 0 = 섭씨(°C), 1 = 화씨(°F)
  refresh: 1,       // 날씨 갱신 주기: 0 = 15분, 1 = 30분, 2 = 1시간
  motion: true,     // 포켓몬 움직이기
  autoTime: true,   // 해 지면 노을/밤 색으로 바꾸기
  clock24: true,    // 24시간제
  // 아래 두 개는 Ubuntu 26.04 이상(gnome 폴더 버전)에서만 써요.
  monitor: -1,      // 포켓몬·시계를 띄울 모니터 번호(0부터). -1 = 주 모니터
  others: true      // 나머지 모니터에도 사진+시간대 색 띄우기. false = 아무것도 안 띄움(GNOME 기본 배경)
};
