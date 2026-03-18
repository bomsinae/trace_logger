# trace_logger

지정한 대상 IP(또는 호스트)에 대해 `traceroute`를 주기적으로 실행하고 결과를 로그 파일에 누적 저장하는 스크립트입니다. 기본 프로토콜은 UDP이며, 옵션으로 ICMP(`traceroute -I`)도 사용할 수 있습니다.

## 요구사항

- Python 3.8+
- 시스템에 `traceroute` 명령어 설치
  - Ubuntu/Debian: `sudo apt install traceroute`
  - RHEL/CentOS/Fedora: `sudo dnf install traceroute` 또는 `sudo yum install traceroute`

## 실행 예시

```bash
python3 trace_logger.py 8.8.8.8 -i 30 -o trace.log
```

- `8.8.8.8` 대상으로 30초마다 traceroute 수행
- 기본적으로 UDP 방식 사용
- 결과를 `trace.log`에 계속 추가
- 중단: `Ctrl + C`

## 주요 옵션

- `target`: 대상 IP 또는 호스트명
- `-i, --interval`: 실행 주기(초), 기본 `60`
- `-o, --output`: 출력 로그 파일 경로 (미지정 시 자동 파일명 생성)
- `-m, --max-hops`: 최대 hop 수, 기본 `30`
- `-w, --wait-seconds`: probe 응답 대기 시간, 기본 `2.0`
- `-q, --queries`: hop당 probe 개수, 기본 `3`
- `--protocol`: `icmp`, `udp`, `tcp` 중 선택, 기본 `udp`
- `--resolve-hostnames`: 역조회 이름 표시 (기본은 `-n`으로 숫자 IP 표시)
- `--count`: 실행 횟수 제한 (`0`은 무한 반복, 기본 `0`)
- `--command`: traceroute 명령어 경로/이름 지정 (기본 `traceroute`)

ICMP로 실행하려면:

```bash
python3 trace_logger.py 8.8.8.8 --protocol icmp
```

일부 환경에서는 ICMP/TCP traceroute에 관리자 권한 또는 `traceroute` 바이너리 capability 설정이 필요할 수 있습니다.
