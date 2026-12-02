# DB 커넥션 풀 고갈 대응 런북

## 증상
- API 응답 지연과 함께 "Timeout waiting for connection from pool" 오류가 급증한다.
- DB CPU는 낮은데 애플리케이션 스레드가 대기 상태로 쌓인다.

## 즉시 조치
- 1. 풀 사용률 대시보드에서 active 커넥션이 최대치(maximumPoolSize)에 붙어 있는지 확인한다.
- 2. DB에서 pg_stat_activity로 idle in transaction 세션을 조회하고 5분 이상 된 세션은 pg_terminate_backend로 종료한다.
- 3. 임시로 풀 크기를 20%만 늘리되 DB max_connections를 넘지 않게 한다.

## 근본 원인 후보
- 트랜잭션을 열어둔 채 외부 API를 호출하는 코드가 커넥션을 오래 점유한다.
- 커넥션 반납 누락(finally 블록에서 close 미호출)이 누수를 일으킨다.
- 슬로우 쿼리로 점유 시간이 길어져 풀이 말라 버린다.
