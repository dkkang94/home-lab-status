# 홈랩 상태 (Home Lab Status)

English: [README.md](README.md)

Proxmox VE 호스트, NAS, UPS, 그리고 그 전력 사용량을 한 페이지에서 보여주는
작고 의존성 없는 홈랩 상태 대시보드입니다. Wake-on-LAN과 전원 끄기 버튼,
편리한 링크 탭이 함께 있습니다.

실제 Proxmox 호스트 2대 + NAS 3대 홈랩에서 쓰던 것을 공유하는 것으로,
각자의 환경에 맞게 고쳐 쓸 수 있습니다. 환경에 따라 달라지는 값은 전부
하나의 `config.json`에 들어 있고, 코드 자체에는 주소나 MAC, 이름이
들어 있지 않습니다.

아래 예제 화면을 참고하세요.

![홈랩 상태 대시보드](docs/screenshot.png)

*데모 스크린샷 — 모든 이름과 주소는 가상의 것입니다.*

![링크 탭](docs/screenshot-links.png)

*링크 탭 — 내부 주소와 Tailscale 주소가 나란히 표시됩니다 (가상 데이터).*

![Projects 탭](docs/screenshot-projects.png)

*Projects 탭 — 빠른 비교를 위한 체크박스 폴더 트리와 소유자별 Repos
체크리스트, 검색, 다운로드와 Personal project(GitLab/GitHub) 통합
표시(전부 가상 데이터).*

## 기능

- **기기 상태** — 설정된 모든 기기를 병렬로 ping합니다. 켜진 기기는
  **On** 표시가, 꺼진 기기는 **Off — no data**가 표시됩니다 (꺼진
  기기의 오래된 통계는 절대 보여주지 않습니다).
- **Proxmox 호스트 + VM 통계** — 각 Proxmox 호스트의 작은 리포터
  스크립트가 1분마다 CPU, RAM, 스토리지 사용량과 VM 목록(템플릿 제외,
  실행 중인 VM 먼저, VM IP는 QEMU 게스트 에이전트 우선·ARP 폴백)을
  보냅니다. 호스트 이름을 클릭하면 VM 목록이 펼쳐지고, 전체/실행 중/
  중지됨 필터를 쓸 수 있습니다.
- **SNMP로 NAS 통계** — Synology, QNAP, TrueNAS, Unraid,
  OpenMediaVault, Asustor, 일반 리눅스 NAS의 CPU 부하, 메모리(플랫폼이
  보고하는 경우), 볼륨별 사용량을 기기별 `nas_profile`로 선택해
  가져옵니다 (벤더 볼륨 MIB가 있으면 그것을, 없으면 표준
  HOST-RESOURCES/UCD MIB를 사용).
- **Wake-on-LAN** — 예상 부팅 시간을 직접 적을 수 있는 매직 패킷 깨우기
  버튼 (예: `WOL (~10 min)`).
- **전원 끄기** — 브라우저에서 두 번 확인한 뒤 다음 중 하나를 실행합니다.
  - NAS: 전용 키로 SSH 접속해 제한된 전원 끄기 명령 하나만 실행
    (플랫폼별 기본값, 예: `sudo -n poweroff`. sudo를 쓰는 경우 그
    명령 하나만 비밀번호 없이 허용), 또는
  - Proxmox 호스트: 호스트의 리포터가 폴링해 한 번만 소비하는
    일회성 명령 플래그를 보고 `shutdown -h now` 실행.
- **UPS 패널 (NUT)** — 모델, 상태, 배터리, 부하, 추정 현재 전력,
  예상 런타임, 입력 전압에 더해 시간대별 요금 구간이 표시되는 24시간
  전력 차트, 일별 kWh/비용 막대, 오늘/주간/월간 합계를 보여줍니다.
  많은 UPS가 NUT로 실제 와트를 보고하지 않아 전력은
  `load% × nominal_watts`로 추정하고, 비용은 설정한 시간대별 요금으로
  계산합니다.
- **집 전체 비교 (선택)** — 전력회사 포털 등에서 내보낸 일별 집 전체
  kWh/비용 JSON 파일을 주면, 매일 홈랩이 집 전체 에너지의 몇 %를
  썼는지 보여줍니다.
- **링크 탭** — 서비스들의 내부 주소와 Tailscale 주소를 나란히 보여주는
  표로, 호스트 그룹순 정렬과 호스트별 필터를 지원합니다.
- **Projects 탭** — 로컬에 모아 둔 소스 코드 프로젝트(예: 참고용으로 클론한
  GitHub 저장소)를 탐색합니다. 왼쪽 체크박스 폴더 트리(비교할 폴더·
  프로젝트를 체크해 비교하기), 검색·정렬, 프로젝트별 폴더와 마지막으로
  받아둔 날짜, 날짜별 zip
  백업과 컬렉션 README/PDF 색인의 원클릭 다운로드를 제공합니다.
- **Personal project** — 본인의 GitLab(자체 호스팅)과 GitHub 프로젝트를 같은
  표에 **Personal project**로 합쳐 GitLab/GitHub 그룹으로 보여주고, 마지막
  활동 날짜와 아카이브 다운로드를 제공합니다(비공개 GitLab 아카이브는
  서버가 토큰으로 대신 받아 주므로 브라우저 로그인이 필요 없습니다).
- **서버 필터** — 서버 탭에서 전체 / Proxmox / NAS 선택.
- **Open (local) / Open (Tailscale)** 버튼 — Tailscale IP가 설정된
  기기마다 표시되며, Tailscale 주소는 LAN 주소 아래에 나옵니다.
- **부팅 보고** — 호스트가 부팅을 마치면 `/boot`로 POST할 수 있고,
  그 시각이 호스트 아래에 표시됩니다.
- **빠른 페이지 로딩** — 상태는 병렬로 계산되고 서버에서 몇 초간
  캐시되며 백그라운드 스레드가 갱신합니다. 페이지는 15초마다 다시
  조회합니다. 레이아웃은 데스크탑 너비 페이지를 휴대폰에서 축소해
  보여주는 방식입니다 (핀치 줌으로 확대).

## 아키텍처

```
                        ┌────────────────────────────────────────────┐
  Browser ──── GET / ──▶│  server.py  (status server, port 8898)     │
           ◀─ /api/status│   · ping devices (parallel)               │
                         │   · SNMP → NAS CPU/volumes                │
                         │   · NUT  → UPS status                     │
                         │   · reads data/stats.json, ups-usage.csv  │
                         │   · WOL magic packets, power-off actions  │
                         └───────▲──────────────────▲────────────────┘
                                 │ POST /stats      │ POST /boot
                                 │ GET /command/<id>│
                    ┌────────────┴───┐      ┌───────┴────────┐
                    │ Proxmox host A │      │ Proxmox host B │   (report-stats.sh
                    │  + its VMs     │      │  + its VMs     │    every minute,
                    └────────────────┘      └────────────────┘    report-boot.sh
  ups-logger.py ── NUT GET VAR ups.load ──▶ data/ups-usage.csv  at boot)
  NAS power-off: server.py ── SSH (dedicated key) ──▶ NAS `sudo -n poweroff`
```

상태는 `data/` 아래 일반 파일(`stats.json`, `status.json`,
`ups-usage.csv`, 일회성 `poweroff-<id>` 플래그)에 저장됩니다.
데이터베이스는 없습니다.

## 요구 사항

- Python 3.9+ (표준 라이브러리만 사용 — pip 설치 불필요)
- 서버를 돌릴 리눅스 박스/VM (LAN에서 상시 켜져 있는 아무 기계)
- 서버 기계에 `ping`과, NAS 통계를 위해 `snmpwalk`(net-snmp)
- 선택: 상태 서버에서 닿을 수 있는 NUT 서버 (UPS 패널용)
- 선택: `curl`이 있는 Proxmox VE 호스트 (호스트/VM 통계와 전원 끄기용)
- 선택: NAS SSH 접속 (NAS 전원 끄기용)
- 선택: Tailscale (Tailscale 주소 열/버튼용으로만 필요)
- 선택: 자체 호스팅 GitLab 및/또는 GitHub 계정 (Step 10의 Personal project
  목록용)

## 설치

### 모든 명령 블록에서 쓰는 기계 역할

이 README의 모든 명령 블록 앞에는 그 명령이 어느 기계용인지 알려주는
**실행 위치:** 줄이 있습니다. 역할은 다음과 같습니다.

| 역할 라벨 | 의미 |
|---|---|
| **상태 서버** | `server.py`를 돌리는 상시 가동 리눅스 박스/VM |
| **각 Proxmox 호스트** | 모니터링하는 모든 Proxmox VE 호스트 (호스트마다 반복) |
| **각 NAS** | 모든 NAS (라벨에 따라 SSH 셸 또는 웹 UI) |
| **브라우저 / 전력회사 웹사이트** | 컴퓨터/휴대폰 브라우저, 전력회사 포털 포함 |
| **VM 내부** | Proxmox 호스트에서 도는 게스트 VM 안의 셸 |

플레이스홀더는 `<status-server-ip>`처럼 생겼고, 각 블록마다 실행 전에
무엇을 바꿔야 하는지 적어 두었습니다.

### 핵심 설치

**실행 위치: 상태 서버** — `<path-to-unpacked-package>`를 이 패키지를
풀거나 클론한 폴더로 바꾸세요:

```bash
sudo mkdir -p /opt/home-lab-status
sudo cp -r <path-to-unpacked-package>/. /opt/home-lab-status/
cd /opt/home-lab-status
cp config.example.json config.json
```

**실행 위치: 상태 서버** — 설정을 편집한 뒤 올바른 JSON인지 확인하세요:

```bash
nano config.json
python3 -m json.tool config.json > /dev/null && echo "config.json OK"
```

**실행 위치: 상태 서버** — 포그라운드 테스트 실행 (Ctrl-C로 중지):

```bash
cd /opt/home-lab-status
python3 server.py
```

**실행 위치: 상태 서버** — 두 번째 터미널에서 API가 응답하는지 확인하세요:

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -m json.tool | head -40
```

**실행 위치: 브라우저 / 전력회사 웹사이트** — `<status-server-ip>`를
상태 서버의 LAN IP로 바꾸세요:

```text
http://<status-server-ip>:8898/
```

**실행 위치: 상태 서버** — systemd 유닛을 설치하세요 (설치 경로가
`/opt/home-lab-status`가 아니거나 서비스 사용자가 `statususer`가
아니면 먼저 `systemd/boot-status.service`와
`systemd/ups-logger.service`를 편집하세요. 사용자가 필요하면
`sudo useradd --system --home /opt/home-lab-status statususer`와
`sudo chown -R statususer /opt/home-lab-status`로 먼저 만드세요):

```bash
cd /opt/home-lab-status
sudo cp systemd/boot-status.service systemd/ups-logger.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now boot-status ups-logger
sudo systemctl status boot-status --no-pager
```

**실행 위치: 상태 서버** — 방화벽: 8898 포트는 LAN과/또는 Tailscale
대역에서만 허용하세요. `<lan-subnet>`(예: `192.168.1.0/24`)을 바꾸세요:

```bash
sudo ufw allow from <lan-subnet> to any port 8898 proto tcp
sudo ufw allow from 100.64.0.0/10 to any port 8898 proto tcp
sudo ufw status | grep 8898
```

선택 연동(Proxmox 리포터, NAS, UPS, 전력회사 데이터, 링크,
Tailscale)은 아래 설정 순서에서 단계별로 설치합니다. 각 단계마다 어떤
명령을 어느 기계에서 실행하는지 정확히 적혀 있습니다.

### 설치 체크리스트

- [ ] 예시에서 `config.json` 생성, 모든 플레이스홀더 교체 완료
- [ ] 페이지 로딩, 기기 On/Off 표시 정상
- [ ] systemd 유닛 활성화, 상태 서버 재부팅 후에도 페이지 동작
- [ ] 방화벽이 8898 포트를 LAN/Tailscale로 제한
- [ ] Proxmox 호스트에 리포터 설치, VM 목록 표시 (Step 2)
- [ ] UPS 패널에 실제 값 표시, 또는 `features.ups`를 `false`로 설정 (Step 4)
- [ ] 기기 1대 WOL 테스트, 기기 1대 전원 끄기 테스트 완료
- [ ] NAS 전원 끄기용 SSH 키가 전용 키이고 sudo가 명령 제한됨 (Step 3)
- [ ] Projects 탭에 컬렉션이 보이거나 `features.projects_tab`를 `false`로 둠 (Step 9)
- [ ] GitLab 토큰 파일이 `chmod 600`이고 읽기 전용 스코프임 (Step 10)

## 설정 순서

이 순서대로 페이지를 쌓아 올리세요. Step 1만 필수이고 이후 단계는 전부
선택이며 서로 독립적입니다. 단계를 건너뛰면 관련 패널, 버튼, 열이
그냥 꺼진 상태로 남습니다. `config.example.json`도 이 단계 순서에
맞춰 정렬돼 있고, 각 단계마다 사용하는 설정 키, 확인 방법, 건너뛰면
어떻게 되는지 적혀 있습니다. 모든 명령 블록에는 실행할 기계가 표시돼
있습니다 (설치의 역할 표 참고).

### 기능 토글 (`features`)

모든 선택 서브시스템에는 최상위 `features` 객체에 ON/OFF 스위치가
있습니다. `false`로 두면 서버가 그 서브시스템을 완전히 건너뛰고
(조회 없음, 엔드포인트 404), 페이지에서도 패널, 탭, 버튼이 숨겨집니다.
키가 없으면 기본값 `true`라서 오래된 설정도 그대로 동작합니다.
현재 플래그는 `/api/status`의 `features`로 보고됩니다.

| 플래그 | Step | `false`의 의미 |
|---|---|---|
| `proxmox_reporter` | 2 | 호스트/VM 통계와 VM 목록 없음. `/stats`와 Proxmox 전원 끄기 비활성화 |
| `nas_snmp` | 3 | SNMP 조회 없음. NAS 줄은 On/Off만 표시 |
| `nas_poweroff` | 3 | NAS 전원 끄기 엔드포인트와 버튼 비활성화 (WOL은 영향 없음) |
| `ups` | 4 | NUT 조회 없음. UPS 패널, 차트, 에너지 합계 숨김 |
| `cost_estimate` | 5 | kWh는 표시, 달러 금액과 요금 범례 전부 생략 |
| `utility_import` | 6 | 집 전체 파일 무시. House–Lab 표 숨김 |
| `links_tab` | 7 | 링크 탭 숨김. 페이지로 링크를 보내지 않음 |
| `tailscale_buttons` | 8 | TS 주소 줄, Open (Tailscale) 버튼, 링크 탭의 Tailscale 열 숨김 |
| `projects_tab` | 9 | Projects 탭 숨김; `/api/projects`, `/api/personal`, `/info/*`가 404 |
| `personal_projects` | 10 | Personal project 그룹 생략; `/api/personal`과 GitLab 아카이브 프록시가 404 |

### Step 1 — 핵심 상태 페이지 (필수)

- **설정:** `bind`, `port`, `data_dir`, `cache_seconds`, `timezone`,
  `broadcast`, 그리고 `devices[]` (기기마다 항목 하나: `name`, `type`
  (`proxmox` | `nas` | `server`), `host_group`, `ip`, `url`).
  Wake-on-LAN 버튼을 쓰려면 `mac` + `wol: true`를 추가하세요
  (`wol_time` / `poweroff_time`은 예상 부팅/종료 시간을 적는 버튼
  라벨일 뿐입니다).
- **건너뛰면:** 페이지 그 자체라 건너뛸 것이 없습니다.

**실행 위치: 상태 서버** — 상태 서버가 각 기기에 닿는지 확인하세요.
`<device-ip>`를 설정한 기기 IP로 차례로 바꾸세요:

```bash
ping -c 2 <device-ip>
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(d['name'], 'On' if d['online'] else 'Off') for d in json.load(sys.stdin)['devices']]"
```

**실행 위치: 브라우저 / 전력회사 웹사이트** — 페이지를 열어 모든
기기가 On/Off를 올바르게 표시하는지 확인하세요. 기기 하나를 뽑거나
ping이 안 되게 해 Off로 바뀌는지 보고, 기기 1대로 WOL을 테스트하세요:

```text
http://<status-server-ip>:8898/
```

### Step 2 — Proxmox 호스트 + 리포터 (선택)

**기능 플래그:** `features.proxmox_reporter` (`false`로 두면 비활성화).

**Proxmox 호스트가 몇 대든** 동작합니다 — 두 대, 다섯 대, 한 대 모두.
호스트마다 `host_groups` 항목 하나와 `devices[]` 항목 하나를 추가하고,
호스트별 `poweroff: {"method": "command-file", "command_id": "<id>"}`를
넣으세요. 그다음 아래처럼 각 호스트에 리포터를 설치합니다. 스크립트의
`COMMAND_ID`는 그 호스트의 `poweroff.command_id`와 같아야 합니다.

**실행 위치: 상태 서버** — 리포터를 Proxmox 호스트 1대로 복사하세요.
`<proxmox-host-ip>`를 바꾸고, 모든 호스트에 반복하세요:

```bash
scp /opt/home-lab-status/report-stats.sh root@<proxmox-host-ip>:/usr/local/bin/report-stats.sh
scp /opt/home-lab-status/report-boot.sh root@<proxmox-host-ip>:/usr/local/bin/report-boot.sh
scp /opt/home-lab-status/systemd/report-boot.service root@<proxmox-host-ip>:/etc/systemd/system/report-boot.service
```

**실행 위치: 각 Proxmox 호스트** — 상태 서버 URL과 이 호스트의 명령
ID를 설정하고, 스크립트를 실행 가능하게 만들고, 값을 확인하세요.
`<status-server-ip>`, `<command-id>`, `<device-name>`
(`config.json`의 이름)을 바꾸세요:

```bash
sed -i 's|^STATUS_URL=.*|STATUS_URL="http://<status-server-ip>:8898"|' /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
sed -i 's|^COMMAND_ID=.*|COMMAND_ID="<command-id>"|' /usr/local/bin/report-stats.sh
sed -i 's|^DEVICE_NAME=.*|DEVICE_NAME="<device-name>"|' /usr/local/bin/report-boot.sh
chmod +x /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
grep -E '^(STATUS_URL|COMMAND_ID|DEVICE_NAME)=' /usr/local/bin/report-stats.sh /usr/local/bin/report-boot.sh
```

**실행 위치: 각 Proxmox 호스트** — 1분마다 실행되는 cron 항목을
설치하세요:

```bash
(crontab -l 2>/dev/null | grep -v report-stats.sh; echo '* * * * * /usr/local/bin/report-stats.sh') | crontab -
crontab -l | grep report-stats
```

**실행 위치: 각 Proxmox 호스트** — 수동 실행을 한 번 테스트하세요
(통계를 보내고 전원 끄기 명령을 폴링합니다. 대기 중인 전원 끄기가
없을 때만 하세요):

```bash
/usr/local/bin/report-stats.sh && echo "reporter run OK"
```

**실행 위치: 각 Proxmox 호스트** — 부팅 완료 보고를 활성화하세요:

```bash
systemctl daemon-reload
systemctl enable --now report-boot.service
systemctl status report-boot.service --no-pager
```

**실행 위치: 각 Proxmox 호스트** — VM의 IP가 목록에 나오도록 QEMU
게스트 에이전트 옵션을 켜세요. `<vmid>`를 바꾸고 VM마다 반복하세요.
(옵션이 적용되려면 VM 재시작이 필요할 수 있습니다. 에이전트가 없으면
리포터가 MAC 기반 ARP 테이블 조회로 폴백합니다.)

```bash
qm set <vmid> --agent 1
qm config <vmid> | grep -i agent
```

**실행 위치: VM 내부** — 게스트 에이전트 패키지를 설치하세요.
Debian/Ubuntu:

```bash
sudo apt update && sudo apt install -y qemu-guest-agent
sudo systemctl enable --now qemu-guest-agent
```

**실행 위치: VM 내부** — 게스트 에이전트 패키지를 설치하세요.
RHEL 계열 (Rocky/Alma/Fedora):

```bash
sudo dnf install -y qemu-guest-agent
sudo systemctl enable --now qemu-guest-agent
```

**실행 위치: 상태 서버** — 리포터 데이터가 도착했는지 확인하세요
(1분 안에 호스트 줄에 CPU/RAM/스토리지 막대와 "VM N개, M개 실행 중"이
표시되고, 호스트 이름을 클릭하면 VM 목록이 펼쳐집니다):

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(d['name'], (d.get('stats') or {}).get('vms') is not None and len(d['stats']['vms']), 'VMs') for d in json.load(sys.stdin)['devices'] if d['type']=='proxmox']"
```

- **건너뛰면:** Proxmox 기기는 On/Off와 WOL은 표시되지만 VM 목록,
  호스트 통계, Proxmox 전원 끄기 버튼 동작이 없습니다.

### Step 3 — NAS 모니터링 + 전원 끄기 (선택)

**기능 플래그:** `features.nas_snmp` (모니터링)와
`features.nas_poweroff` (전원 끄기 버튼/엔드포인트).

기기별 `nas_profile`로 선택하는 지원 NAS 플랫폼:

| `nas_profile` | 플랫폼 | 사용하는 SNMP 데이터 | 기본 전원 끄기 명령 |
|---|---|---|---|
| `synology` | Synology DSM | 호스트 CPU + Synology 볼륨 MIB | `sudo -n poweroff` |
| `qnap` | QNAP QTS / QuTS hero | 호스트 CPU + QNAP 볼륨 표 (EX 바이트, 레거시 인간 크기, hrStorage 폴백) | `sudo -n /sbin/poweroff` |
| `truenas` | TrueNAS SCALE / CORE | 호스트 CPU + hrStorage 볼륨 + UCD 메모리 | `sudo -n shutdown -p now` |
| `unraid` | Unraid | 호스트 CPU + hrStorage 볼륨 + UCD 메모리 | `poweroff` (root로) |
| `omv` | OpenMediaVault | 호스트 CPU + hrStorage 볼륨 + UCD 메모리 | `sudo -n poweroff` |
| `asustor` | Asustor ADM | 호스트 CPU + hrStorage 볼륨 + UCD 메모리 | `sudo -n poweroff` |
| `generic` | 모든 리눅스 NAS (Debian/Ubuntu/…) | 호스트 CPU + hrStorage 볼륨 + UCD 메모리 | `sudo -n poweroff` |

- **설정:** `snmp_community` (읽기 전용 SNMPv2c 커뮤니티. v2c 문자열은
  평문이므로 읽기 전용 커뮤니티를 쓰고, 플랫폼이 허용하면 SNMP를
  상태 서버로 제한하세요), 기기별 `nas_profile` (기본 `synology`),
  그리고 기기별 전원 끄기 블록
  `poweroff: {"method": "ssh", "user": ..., "key": ..., "command": ...}`.
  `command`를 생략하면 위 프로필 기본값이 쓰이고, 명시한 `command`가
  항상 우선합니다.
- **메모리 막대:** NAS가 UCD-SNMP 메모리 OID(대부분의 리눅스 기반
  플랫폼)나 QNAP 메모리 스칼라에 응답하면 그 줄에도 RAM 막대가
  표시됩니다. 플랫폼이 응답하지 않으면 막대는 그냥 생략됩니다.

먼저 전용 키를 한 번 만드세요. 아래 모든 플랫폼 소절이 이 키를 씁니다.

**실행 위치: 상태 서버** — NAS 전원 끄기 전용 SSH 키를 만드세요
(비밀번호 없이 Enter. 이 키는 무인으로 동작해야 합니다):

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_nas -C "home-lab-status-nas-poweroff"
cat ~/.ssh/id_ed25519_nas.pub
```

그다음 자기 플랫폼 소절을 따라 하세요. 각 소절은 상태 서버에서의
같은 두 테스트로 끝납니다: 무해한 `sudo -n -l` 확인(또는 플랫폼
동등 명령)과, 준비됐을 때만 하는 실제 전원 끄기 + WOL 깨우기입니다.

#### Synology DSM (`nas_profile: synology`)

**실행 위치: 각 NAS (웹 UI)** — SNMP, SSH, Wake on LAN을 활성화하세요:

```text
DSM → Control Panel → Terminal & SNMP → SNMP: SNMP 서비스 활성화,
SNMPv2c 커뮤니티 = <community> (읽기 전용). 적용.
DSM → Control Panel → Terminal & SNMP → Terminal: SSH 서비스 활성화 (포트 22). 적용.
DSM → Control Panel → User & Group: 전원 끄기 사용자(예: nasuser)가 있는지,
~/.ssh가 동작하도록 사용자 홈 서비스가 켜져 있는지 확인.
DSM → Control Panel → Hardware & Power → Power Recovery: Wake on LAN 활성화.
```

**실행 위치: 상태 서버** — SNMP가 응답하는지 확인하세요.
`<community>`와 `<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.6574.3.1.1.2
```

**실행 위치: 각 NAS (SSH)** — 전원 끄기 사용자에게 공개키를
설치하세요. `<public-key-line>`을 위에 출력된 전체 줄로 바꾸세요:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**실행 위치: 각 NAS (SSH)** — 비밀번호 없는 sudo 명령을 정확히
하나만 허용하세요. `<nas-user>`를 바꾸세요:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**실행 위치: 상태 서버** — 무해한 테스트: 키 로그인이 되고 sudo가
poweroff 명령만 허용하는지 확인합니다 (아무것도 종료되지 **않습니다**).
`<nas-user>`와 `<nas-ip>`를 바꾸세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 다시 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

참고: DSM 업데이트가 `/etc/sudoers.d/`를 초기화할 수 있습니다.
DSM 업데이트 후 전원 끄기가 안 되면 sudoers 블록을 다시 실행하세요.

#### QNAP QTS (`nas_profile: qnap`)

QTS SSH 로그인은 root와 동등한 `admin` 계정으로 제한됩니다. 기본
명령 `sudo -n /sbin/poweroff`는 펌웨어에서 `sudo`가 실제로 필요한지
여부와 관계없이 동작합니다. QTS 빌드에 `sudo`가 없으면
`poweroff.command`를 `/sbin/poweroff`로 설정하세요.

**실행 위치: 각 NAS (웹 UI)** — SNMP, SSH, Wake on LAN을 활성화하세요:

```text
QTS → Control Panel → System → SNMP: SNMP 서비스 활성화, SNMPv2c
커뮤니티 = <community>, 포트 161. 적용.
QTS → Control Panel → Network & File Services → Telnet/SSH: SSH 활성화
(포트 22). 적용.
QTS → Control Panel → System → Power → Power Recovery: Wake on LAN 활성화
(모델에 있는 경우. 없으면 NAS BIOS/UEFI에서 WOL 활성화).
```

**실행 위치: 상태 서버** — QNAP 볼륨 표를 포함해 SNMP가 응답하는지
확인하세요. `<community>`와 `<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.24681.1.3.17.1.2
```

**실행 위치: 각 NAS (SSH)** — `admin`으로 로그인해 공개키를
설치하세요. `<public-key-line>`을 바꾸세요:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**실행 위치: 상태 서버** — 무해한 테스트: admin 키 로그인이 되는지
확인합니다 (아무것도 종료되지 **않습니다**). `<nas-ip>`를 바꾸세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas admin@<nas-ip> 'id; command -v sudo poweroff'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas admin@<nas-ip> 'sudo -n /sbin/poweroff'
```

참고: QTS 재부팅/업데이트 후 키가 동작하지 않으면(일부 모델은 admin
홈이 초기화될 수 있음), 같은 `authorized_keys` 내용을 영속 설정
파티션에 있는 `/etc/config/ssh/authorized_keys`에 복사하세요.

#### TrueNAS SCALE / CORE (`nas_profile: truenas`)

TrueNAS는 미들웨어로 SSH 키를 관리합니다. 웹 UI에 키를 붙여넣으세요.
NAS의 `authorized_keys`를 직접 편집하면 덮어써지므로 **하지 마세요**.
종료 명령에 sudo가 허용된 `admin` 사용자(SCALE)나 직접 만든
사용자(CORE)를 쓰세요.

**실행 위치: 각 NAS (웹 UI)** — SNMP, SSH, sudo 명령을 활성화하세요:

```text
TrueNAS → System Settings → Services: SNMP 활성화(커뮤니티 =
<community> 설정)와 SSH 활성화. 둘 다 자동 시작 설정.
TrueNAS → Credentials → Local Users → admin (또는 사용자): 상태 서버의
공개키 줄을 "SSH Public Key"에 붙여넣기. "Allow Sudo" 활성화.
"Sudo Commands"에 추가: /usr/sbin/shutdown
Wake on LAN: 기계의 BIOS/UEFI NIC 설정에서 활성화
(TrueNAS UI에는 WOL 토글이 없습니다).
```

**실행 위치: 상태 서버** — SNMP가 응답하는지 확인하세요.
`<community>`와 `<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.4.1.2021.4.5
```

**실행 위치: 상태 서버** — 무해한 테스트: 키 로그인이 되고 sudo가
종료 명령을 나열하는지 확인합니다 (아무것도 종료되지 **않습니다**).
`<nas-user>`와 `<nas-ip>`를 바꾸세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n shutdown -p now'
```

#### Unraid (`nas_profile: unraid`)

Unraid SSH는 root 로그인입니다. `/root`는 램디스크라 키가 재부팅 후에도
남으려면 플래시 드라이브(`/boot/config/ssh/authorized_keys`)에 있어야
합니다. 아래 블록은 두 곳 모두에 키를 설치합니다. Unraid는 모든
버전에 SNMP 에이전트를 포함하지 않습니다. Settings에 SNMP 서비스가
없으면 먼저 Community Applications에서 **SNMP** 플러그인을
설치하세요.

**실행 위치: 각 NAS (웹 UI)** — SSH와 SNMP를 활성화하세요:

```text
Unraid → Settings → Management Access: SSH 활성화 (포트 22).
Unraid → Apps (Community Applications): Settings에 SNMP 서비스가 없으면
SNMP 플러그인 설치. 그다음 활성화하고 커뮤니티 = <community> 설정.
Wake on LAN: 기계의 BIOS/UEFI NIC 설정에서 활성화.
```

**실행 위치: 각 NAS (SSH)** — `root`로 로그인해 공개키를 영속적으로
설치하세요. `<public-key-line>`을 바꾸세요:

```bash
mkdir -p /boot/config/ssh ~/.ssh
echo '<public-key-line>' >> /boot/config/ssh/authorized_keys
cp /boot/config/ssh/authorized_keys ~/.ssh/authorized_keys
chmod 700 ~/.ssh
chmod 600 ~/.ssh/authorized_keys /boot/config/ssh/authorized_keys
```

**실행 위치: 상태 서버** — SNMP가 응답하는지 확인하세요.
`<community>`와 `<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
```

**실행 위치: 상태 서버** — 무해한 테스트: root 키 로그인이 되는지
확인합니다 (아무것도 종료되지 **않습니다**). `<nas-ip>`를 바꾸세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas root@<nas-ip> 'id; command -v poweroff powerdown'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다** (Unraid는 종료 시 어레이를 깨끗이 중지합니다.
빌드에 `powerdown`이 있으면 `poweroff.command`를 그걸로 설정해도
됩니다). 이후 WOL 버튼으로 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas root@<nas-ip> 'poweroff'
```

#### OpenMediaVault (`nas_profile: omv`)

**실행 위치: 각 NAS (웹 UI)** — SSH, SNMP, 전원 끄기 사용자를
활성화하세요:

```text
OMV → Services → SSH: SSH 활성화 (포트 22).
OMV → System → Plugins: Services에 SNMP 항목이 없으면
openmediavault-snmp 설치. 그다음 Services → SNMP: 활성화, 커뮤니티 = <community>.
OMV → System → Users: 전원 끄기 사용자(예: nasuser) 생성/편집,
"ssh" 그룹에 추가하고, SSH public keys 아래에 상태 서버의 공개키 줄
붙여넣기 (OMV가 authorized_keys를 관리합니다).
Wake on LAN: 기계의 BIOS/UEFI NIC 설정에서 활성화.
```

**실행 위치: 상태 서버** — SNMP가 응답하는지 확인하세요.
`<community>`와 `<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
```

**실행 위치: 각 NAS (SSH)** — `root`로 로그인(또는 sudo 사용)해
비밀번호 없는 sudo 명령을 정확히 하나만 허용하세요. `<nas-user>`를
바꾸세요:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | tee /etc/sudoers.d/poweroff
chmod 440 /etc/sudoers.d/poweroff
visudo -cf /etc/sudoers.d/poweroff
```

**실행 위치: 상태 서버** — 무해한 테스트 (아무것도 종료되지
**않습니다**). `<nas-user>`와 `<nas-ip>`를 바꾸세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

#### Asustor ADM (`nas_profile: asustor`)

**실행 위치: 각 NAS (웹 UI)** — SSH와 SNMP를 활성화하세요:

```text
ADM → Settings → Services → Terminal: SSH 서비스 활성화 (포트 22).
ADM → Settings → Services → SNMP: SNMP 활성화, 커뮤니티 = <community>.
ADM → Settings → Hardware → Power: Wake on LAN 활성화 (있는 경우.
없으면 BIOS/UEFI NIC 설정 사용).
```

**실행 위치: 각 NAS (SSH)** — `admin`(구형 ADM은 `root`)으로
로그인해 공개키를 설치하세요. `<public-key-line>`을 바꾸세요:

```bash
mkdir -p ~/.ssh
chmod 700 ~/.ssh
echo '<public-key-line>' >> ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
```

**실행 위치: 각 NAS (SSH)** — 비밀번호 없는 sudo 명령을 정확히
하나만 허용하세요 (root로 로그인하고 `poweroff.command`를
`poweroff`로 설정한 경우 건너뛰세요). `<nas-user>`를 바꾸세요:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**실행 위치: 상태 서버** — SNMP와 키 로그인을 확인하세요 (무해함.
아무것도 종료되지 **않습니다**). `<community>`, `<nas-user>`,
`<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 깨우세요:

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

#### 일반 리눅스 NAS (`nas_profile: generic`)

파일을 제공하는 모든 Debian/Ubuntu(또는 유사) 박스. 아래 명령은
`apt`를 씁니다. 배포판에 맞게 패키지 이름을 조정하세요.

**실행 위치: 각 NAS (SSH)** — SNMP 에이전트와 SSH 서버를 설치하고
설정하세요. `<community>`를 바꾸세요:

```bash
sudo apt update
sudo apt install -y snmpd openssh-server
sudo sed -i "s/^rocommunity .*/rocommunity <community>/" /etc/snmp/snmpd.conf
grep -E '^rocommunity' /etc/snmp/snmpd.conf
sudo systemctl enable --now snmpd ssh
```

**실행 위치: 각 NAS (SSH)** — 전원 끄기 사용자를 만들고(있으면
건너뛰세요) 공개키를 설치하세요. `<nas-user>`와
`<public-key-line>`을 바꾸세요:

```bash
sudo useradd -m -s /bin/bash <nas-user> 2>/dev/null || true
sudo -u <nas-user> mkdir -p /home/<nas-user>/.ssh
echo '<public-key-line>' | sudo tee -a /home/<nas-user>/.ssh/authorized_keys > /dev/null
sudo chown -R <nas-user>:<nas-user> /home/<nas-user>/.ssh
sudo chmod 700 /home/<nas-user>/.ssh
sudo chmod 600 /home/<nas-user>/.ssh/authorized_keys
```

**실행 위치: 각 NAS (SSH)** — 비밀번호 없는 sudo 명령을 정확히
하나만 허용하세요. `<nas-user>`를 바꾸세요:

```bash
printf '%s ALL=(root) NOPASSWD: /sbin/poweroff\n' '<nas-user>' | sudo tee /etc/sudoers.d/poweroff
sudo chmod 440 /etc/sudoers.d/poweroff
sudo visudo -cf /etc/sudoers.d/poweroff
```

**실행 위치: 상태 서버** — SNMP와 키 로그인을 확인하세요 (무해함.
아무것도 종료되지 **않습니다**). `<community>`, `<nas-user>`,
`<nas-ip>`를 바꾸세요:

```bash
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.3.3.1.2
snmpwalk -v2c -c <community> <nas-ip> 1.3.6.1.2.1.25.2.3.1.3
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n -l'
```

**실행 위치: 상태 서버** — 실제 테스트 준비가 됐을 때만: 이 명령은
NAS 전원을 **끕니다**. 이후 WOL 버튼으로 깨우세요 (먼저 기계의
BIOS/UEFI NIC 설정에서 WOL을 활성화하세요):

```bash
ssh -i ~/.ssh/id_ed25519_nas <nas-user>@<nas-ip> 'sudo -n poweroff'
```

- **확인 (모든 플랫폼):** NAS 줄에 CPU와 볼륨별 막대가 표시되고
  (플랫폼이 메모리 OID에 응답하면 RAM 막대도), 무해한 테스트가
  의도한 명령만 나열합니다. 그다음 페이지에서 전원 끄기를 한 번
  테스트하고 WOL로 NAS를 깨우세요.
- **건너뛰면:** NAS 기기는 On/Off만 표시됩니다 — 볼륨 막대 없음,
  전원 끄기 없음 (Step 1에서 설정했다면 WOL은 동작).

### Step 4 — NUT로 UPS 연결 (선택)

**기능 플래그:** `features.ups` (`false`로 두면 UPS 패널 전체와
에너지 로깅 표시 비활성화).

UPS 하드웨어는 홈랩마다 많이 다르므로, 이 단계는 각자의 장비에
맞춥니다:

- **설정:** `ups.host`, `ups.port` (기본 3493), `ups.name` (NUT UPS
  이름, 예: `ups`), `ups.nominal_watts` (UPS 와트 정격, 예: 1000W
  장비는 1000). 패널을 끄려면 `ups` 블록 전체를 제거하세요.
- **숫자 계산 방식:** 서버는 NUT에서 `ups.load`(퍼센트)를 읽어
  `load% × nominal_watts`로 와트를 추정합니다. 많은 UPS(USB로 연결한
  인기 CyberPower/APC 모델 포함)가 실제 와트를 보고하지 않기
  때문입니다. UPS가 `ups.realpower`를 보고하더라도 이 버전에서는
  부하 기반 추정입니다 — 에너지/비용 수치는 추정치로 보세요.

**실행 위치: 상태 서버** — 패널을 켜기 전에 NUT가 응답하는지
확인하세요. `<ups-name>`과 `<nut-host>`를 바꾸세요:

```bash
upsc <ups-name>@<nut-host> | grep -E '^(ups\.(load|status|model)|battery\.charge|input\.voltage)'
```

**실행 위치: 상태 서버** — 기록이 쌓이도록 사용량 로거가 돌고
있는지 확인하세요:

```bash
sudo systemctl enable --now ups-logger
sudo journalctl -u ups-logger -n 20 --no-pager
tail -3 /opt/home-lab-status/data/ups-usage.csv
```

**실행 위치: 상태 서버** — API에 UPS 데이터가 실리는지 확인하세요:

```bash
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; u=json.load(sys.stdin)['ups']; print(u.get('model'), u.get('status'), u.get('load'), u.get('charge'))"
```

- **건너뛰면:** UPS 패널, 에너지 차트, 비용 합계가 없습니다.
  페이지 나머지는 영향 없습니다.

### Step 5 — 전기요금 추정 (선택)

**기능 플래그:** `features.cost_estimate` (`false`로 두면 kWh만
표시, 달러 없음).

- **설정:** `rates.*` — `summer_months` (여름 열을 쓰는 달),
  `peak_start`/`peak_end` (피크 구간, 24시간), `part_peak_hours`
  (준피크 시간 목록. 나머지 시간은 오프피크), 그리고 $/kWh 단위의
  `peak_winter` / `part_peak_winter` / `peak_summer` /
  `part_peak_summer` / `off_peak`, 차트 아래 표시되는 `legend` 텍스트.
  어떤 요금제에도 맞출 수 있습니다: 정액 요금제는 모든 구간을 같게,
  2구간 요금제는 `part_peak_hours`를 비우고, 계절 요금제는
  `summer_months`를 조정하세요. 피크 *구간*이 16–21이 아니면
  `page.html`의 구간 음영(`drawChart`)도 조정하세요.

**실행 위치: 상태 서버** — 요금을 편집하고 재시작한 뒤, API가
보고하는 범례가 요금제와 맞는지 확인하세요:

```bash
cd /opt/home-lab-status
nano config.json
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; print(json.load(sys.stdin)['usage'].get('legend'))"
```

- **확인:** 24시간 차트에 색상 요금 구간이 표시되고 범례가 요금제와
  맞습니다. UPS 패널 아래 오늘/주간/월간 비용이 표시됩니다
  (Step 4 로깅 데이터 필요).
- **건너뛰면:** 에너지는 kWh로 표시되지만 비용은 예시 요금을 씁니다
  — 교체하거나 달러 수치는 무시하세요. (비용은 기본료와 세금을
  제외한 추정치입니다.)

### Step 6 — 집 전체 전력회사 데이터 가져오기 (선택)

**기능 플래그:** `features.utility_import` (`false`로 두면 전력회사
파일 무시).

홈랩이 매일 집 전체 에너지의 몇 %를 썼는지 보여줍니다.

- **설정:** `utility_daily_file` (일별 집계 JSON 파일 경로
  `[{date, kwh, cost}]` — `utility-daily.example.json` 참고)과
  `lab_start_date` (홈랩 로깅이 완전한 첫 날짜. 이전 날짜는 부분
  날짜가 비율을 왜곡하지 않도록 홈랩 %를 표시하지 않습니다).

**실행 위치: 브라우저 / 전력회사 웹사이트** — 예시, PG&E Green
Button (구간 CSV를 내보내는 모든 전력회사에 같은 형태가 동작합니다):

```text
1. PG&E 계정에 로그인하세요 (myaccount.pge.com).
2. 사용량 / 데이터 다운로드 아래 "Download My Data" (Green Button)를 여세요.
3. 전기를 선택하고 날짜 범위(예: 최근 30-90일. 데이터는 약 2일 지연)를 정하세요.
4. CSV를 다운로드하세요. PG&E 전기 내보내기는 시간별입니다.
5. CSV를 상태 서버로 옮기세요. 예: ~/utility-hourly.csv.
```

**실행 위치: 상태 서버** — 시간별 CSV를 일별 JSON으로 집계하세요.
스크립트는 헤더 이름으로 날짜/kWh/비용 열을 자동 감지합니다 (PG&E
헤더 포함). 전력회사 헤더가 다르면 `find_col` 패턴을 조정하세요.
`<utility-hourly.csv>`를 다운로드한 파일로 바꾸세요:

```bash
cd /opt/home-lab-status
cat > aggregate-utility.py <<'EOF'
import csv, json, sys
src, dst = sys.argv[1], sys.argv[2]
def find_col(row, *names):
    for k in row:
        lk = k.strip().lower()
        if any(n in lk for n in names):
            return k
    raise SystemExit(f"column not found: {names} in {list(row)}")
daily = {}
lines = [l for l in open(src) if l.strip()]
# some utilities prepend account/header rows: start at the real column header
start = next(i for i, l in enumerate(lines) if "date" in l.lower() and "," in l)
rows = [r for r in csv.DictReader(lines[start:]) if r and any(v for v in r.values() if v)]
rows = [r for r in rows if r[find_col(r, "date")] and r[find_col(r, "date")][:4].isdigit()]
for r in rows:
    d = r[find_col(r, "date")].strip()[:10]
    try:
        kwh = float(r[find_col(r, "kwh", "usage")].replace("$", "").replace(",", "") or 0)
        cost = float(r[find_col(r, "cost", "charge", "$")].replace("$", "").replace(",", "") or 0)
    except (ValueError, SystemExit):
        continue
    e = daily.setdefault(d, {"date": d, "kwh": 0.0, "cost": 0.0})
    e["kwh"] += kwh; e["cost"] += cost
out = [{"date": d, "kwh": round(v["kwh"], 2), "cost": round(v["cost"], 2)} for d, v in sorted(daily.items())]
json.dump(out, open(dst, "w"), indent=1)
print(len(out), "days ->", dst)
EOF
python3 aggregate-utility.py <utility-hourly.csv> utility-daily.json
head -5 utility-daily.json
```

**실행 위치: 상태 서버** — 설정을 집계 파일로 지정하고 재시작하세요.
`<first-full-lab-date>`(YYYY-MM-DD)를 홈랩 로깅이 완전히 커버하는
첫 날짜로 바꾸세요:

```bash
cd /opt/home-lab-status
python3 - <<'EOF'
import json
c = json.load(open("config.json"))
c["utility_daily_file"] = "utility-daily.json"
c["lab_start_date"] = "<first-full-lab-date>"
json.dump(c, open("config.json", "w"), indent=1)
print("utility_daily_file set")
EOF
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; print(json.load(sys.stdin)['usage'].get('pge'))"
```

- **⚠️ 개인정보:** 전력회사 원본 내보내기에는 헤더 행에 이름, 서비스
  주소, 계정 번호가 들어 있습니다. **원본 내보내기를 커밋하거나
  공유하지 마세요.** 이 페이지가 읽는 파일에는 제거된 일별 집계
  (`date/kwh/cost`)만 두세요. 주간/월간으로 위 다운로드 + 집계 단계를
  반복해 갱신하세요.
- **확인:** 일별 차트 아래 Lab % 열이 있는 House–Lab 표가 표시됩니다.
  하루치를 전력회사 포털과 대조해 확인하세요.
- **건너뛰면:** House–Lab 비교 표가 없습니다. 홈랩만의 에너지
  (Step 4/5)는 계속 표시됩니다.

### Step 7 — 링크 탭 + 호스트 그룹 (선택)

**기능 플래그:** `features.links_tab` (`false`로 두면 링크 탭 숨김).

- **설정:** `links[]` 행 `{name, host, internal, tailscale}`.
  `host`는 Step 2의 `host_groups` id와 일치합니다. 호스트가 몇 개든
  동작합니다: 필터 버튼은 실제로 존재하는 그룹으로 생성되고, 행은
  호스트 그룹순, 그다음 이름순으로 정렬됩니다.

**실행 위치: 상태 서버** — 링크를 편집하고 재시작한 뒤, API가
페이지로 보내는 내용을 확인하세요:

```bash
cd /opt/home-lab-status
nano config.json
sudo systemctl restart boot-status
curl -s http://127.0.0.1:8898/api/status | python3 -c "import sys,json; [print(l['host'], l['name'], l['internal']) for l in json.load(sys.stdin)['links']]"
```

**실행 위치: 브라우저 / 전력회사 웹사이트** — 링크 탭을 여세요.
각 호스트 필터 버튼이 그 호스트 링크만 보여주고, 주소를 클릭하면
열려야 합니다:

```text
http://<status-server-ip>:8898/   →   Links tab
```

- **건너뛰면:** `links`를 비워 두세요 — 탭에 빈 표가 표시됩니다.

### Step 8 — Tailscale 주소 (선택)

**기능 플래그:** `features.tailscale_buttons` (`false`로 두면 TS
주소, Open (Tailscale) 버튼, 링크 탭 Tailscale 열 숨김).

- **설정:** 기기별 `tailscale_ip` (Step 1)와 링크별 `tailscale` URL
  (Step 7). Tailscale IP가 있는 기기는 LAN 주소 아래에 `TS <ip>` 줄이
  표시되고 **Open (local)** 옆에 **Open (Tailscale)** 버튼이
  생깁니다. 링크는 Tailscale 열을 채웁니다.

**실행 위치: 상태 서버** — 상태 서버 자신의 Tailscale IP를 찾으세요
(`links`에 넣고 휴대폰에서 사용):

```bash
tailscale ip -4
```

**실행 위치: 각 Proxmox 호스트** — 그 호스트의 `devices[].tailscale_ip`
항목용 Tailscale IP를 찾으세요 (호스트마다 반복. Tailscale이 없는
호스트는 건너뛰세요 — LAN 서브넷 라우트를 광고하면 그래도 닿을 수
있습니다):

```bash
tailscale ip -4
```

**실행 위치: 브라우저 / 전력회사 웹사이트** — LAN 밖에 있는
Tailscale 연결 휴대폰에서 페이지가 Tailscale로 로딩되고 Open
(Tailscale)이 각 기기에 닿는지 확인하세요.
`<status-server-tailscale-ip>`를 바꾸세요:

```text
http://<status-server-tailscale-ip>:8898/
```

- **건너뛰면:** 로컬 주소와 Open (local) 버튼만 표시됩니다.

### Step 9 — Projects 탭 (선택)

**기능 플래그:** `features.projects_tab` (`false`로 두면 Projects 탭이
숨겨지고 관련 엔드포인트가 꺼집니다).

Projects 탭은 *프로젝트 정보 백업*을 표시합니다. 로컬에 보관하는 소스 코드
컬렉션(예: 참고용으로 클론한 GitHub 저장소)의 날짜별 스냅샷 폴더이며,
가장 최신 날짜 폴더가 자동으로 사용됩니다.

- **설정:** `projects.info_dir` — 날짜별 하위 폴더 `YYYY-MM-DD/`를 담는
  폴더입니다. 각 폴더에는 `readme.md`, 프로젝트별 zip, `readme.pdf`가
  들어갑니다. `projects.clones_dir`는 선택 사항으로, 지정하면 각
  프로젝트의 마지막 fetch 날짜를 `<clones_dir>/<path>/.git/FETCH_HEAD`에서
  읽습니다(없으면 `.git` 또는 폴더 수정 시각).
- **readme.md 형식:** `Path | Project | Description | Repo | Commit | Zip |
  Size` 열의 마크다운 표 하나와 선택 열 `Fetched`(`YYYY-MM-DD`)입니다.
  `Project`는 마크다운 링크로 쓸 수 있고 아카이브 URL이 됩니다.
  `Total: 96M` 같은 헤더 줄이 표시 총량을 정하고, 없으면 크기를 합산합니다.
  번들 데모(`demo/projects-info/2026-01-15/`)가 형식의 완전한 예시이며
  전부 가상의 프로젝트입니다.
- **비교:** 폴더 트리의 체크박스(폴더, GitLab/GitHub 그룹, 개별 프로젝트)를
  켜면 표에는 체크한 프로젝트만 표시되어 나란히 비교하기 편합니다. 트리 위
  **All Expanded** / **All Collapsed** 버튼으로 모든 폴더를 한 번에 펼치고
  접을 수 있습니다. 트리 아래에는 소유자별로 묶은 **Repos** 체크리스트가
  있어 같은 펼치기·접기 버튼, **All checked** / **All unchecked** 버튼과
  필터 입력으로 리포 단위로 켜고 끌 수 있으며,
  체크 상태는 트리와 동기화됩니다. 리포 이름을 누르면 그 리포만 표시되고,
  맨 위 **All repos** 행을 누르면 전체가 다시 선택됩니다. 검색·정렬은
  체크된 집합 위에 그대로 적용됩니다.
- **다운로드:** 각 행의 Download 버튼은 날짜 폴더의 해당 프로젝트 zip을,
  README.md / PDF 버튼은 색인 파일을 제공합니다. 날짜 폴더 안의 `.zip`,
  `.md`, `.pdf` 파일명만 제공되며 경로 이탈은 거부됩니다.

**실행 위치: 상태 서버** — `projects.info_dir`를 백업 폴더(또는 처음
확인용으로 데모 폴더)로 지정하고 재시작한 뒤 API를 확인합니다:

```bash
curl -s http://127.0.0.1:8898/api/projects | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['date'], d['count'], 'projects,', d['total'])"
curl -sI http://127.0.0.1:8898/info/readme.pdf | head -3
```

**실행 위치: 브라우저 / 전력회사 웹사이트** — Projects 탭을 열고 트리에서
폴더를 펼치고 프로젝트를 검색해 zip 하나를 받아 봅니다:

```text
http://<status-server-ip>:8898/
```

- **건너뛰면:** Projects 탭이 비어 있습니다. 완전히 숨기려면
  `features.projects_tab: false`로 두세요.

### Step 10 — Personal project: GitLab + GitHub (선택)

**기능 플래그:** `features.personal_projects` (`false`로 두면 Personal
project 그룹이 생략됩니다. Step 9의 탭이 필요합니다).

자체 호스팅 GitLab 및/또는 GitHub의 본인 프로젝트가 Projects 표에
**Personal project**로 나타나고, 트리에서 GitLab/GitHub 그룹으로 나뉘며
마지막 활동 날짜가 표시됩니다. 프로젝트명은 프로젝트 페이지로 연결되고,
Download는 소스 아카이브를 받습니다(GitLab 아카이브는 서버가 토큰으로
대신 받아 주므로 비공개 프로젝트도 브라우저 로그인 없이 됩니다).

- **설정:** `projects.personal.gitlab_url`(GitLab 기본 URL),
  `projects.personal.gitlab_token_file`(`read_api` 스코프 개인 액세스
  토큰 파일 경로), 및/또는 `projects.personal.github_user`(공개 저장소만,
  토큰 불필요). 한쪽만 써도 됩니다. 결과는 10분 캐시됩니다.
- **데모 모드:** `projects.personal.demo_file`을 지정하면 API를 호출하지
  않고 JSON 파일의 예제 항목을 제공합니다(데모 설정과 스크린샷용).

**실행 위치: 브라우저 / 전력회사 웹사이트** — GitLab 토큰을 만듭니다:
GitLab → 아바타 → **Preferences → Access tokens → Add new token**,
스코프는 **`read_api`**만 선택하고 토큰을 복사합니다.

**실행 위치: 상태 서버** — 토큰을 서버 사용자만 읽을 수 있는 파일에
저장하고 두 소스를 확인합니다:

```bash
umask 077
printf '%s' '<paste-token>' > ~/.gitlab-token
chmod 600 ~/.gitlab-token
curl -s http://127.0.0.1:8898/api/personal | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d['items']), 'personal projects, errors:', d['errors'])"
```

- **건너뛰면:** Projects 탭에는 Step 9 컬렉션만 표시됩니다.

## 설정 레퍼런스 (`config.json`)

설정 순서대로:

| Step | 키 | 의미 |
|---|---|---|
| 1 | `bind`, `port` | 수신 주소/포트 (기본 0.0.0.0 / 8898) |
| 1 | `data_dir` | 프로젝트 폴더 기준 상태 디렉터리 (기본 `data`) |
| 1 | `cache_seconds` | `/api/status` 결과를 캐시하는 시간 (기본 5) |
| 1 | `timezone` | 일별/시간별 에너지 구간용 IANA 시간대 |
| 1 | `broadcast` | WOL 매직 패킷용 LAN 브로드캐스트 주소 |
| 1 | `devices[]` | 기기마다 항목 하나 (아래 필드) |
| 2 | `host_groups` | `[{id, label}]` — Proxmox 호스트마다 하나(개수 무제한)와 `nas` 등. 필터와 배지를 구동 |
| 3 | `snmp_community` | NAS 조회용 SNMPv2c 커뮤니티 |
| 3 | `devices[].nas_profile` | NAS 플랫폼: `synology` (기본) / `qnap` / `truenas` / `unraid` / `omv` / `asustor` / `generic`. SNMP 표 + 기본 전원 끄기 명령 선택 |
| 4 | `ups.host/port/name/nominal_watts` | NUT 서버 + UPS 이름. 와트 추정 = 부하% × 정격 |
| 5 | `rates.*` | 시간대별 요금: 여름 달, 피크 구간, 준피크 시간, 구간별 $/kWh, 범례 텍스트 |
| 6 | `utility_daily_file` | `[{date, kwh, cost}]` 집 전체 일별 합계 JSON 파일 (`utility-daily.example.json` 참고). `null`이면 비교 비활성화 |
| 6 | `lab_start_date` | 홈랩 에너지 로깅이 완전한 첫 날짜. 이전 날짜는 홈랩 % 미표시(부분 날짜 왜곡 방지). `null` = 항상 표시 |
| 7 | `links[]` | 링크 탭용 `{name, host, internal, tailscale}` 행. 호스트 그룹순, 이름순 정렬 |
| 8 | `devices[].tailscale_ip`, `links[].tailscale` | 기기와 링크별 Tailscale 주소/버튼. 비어 있거나 없으면 숨김 |
| 9 | `projects.info_dir` | 날짜별 프로젝트 정보 백업 폴더(`YYYY-MM-DD/readme.md` + zip + `readme.pdf`); 최신 폴더 표시 |
| 9 | `projects.clones_dir` | 선택: 로컬 클론 루트; `.git/FETCH_HEAD`에서 마지막 fetch 날짜 제공 |
| 10 | `projects.personal.gitlab_url`, `projects.personal.gitlab_token_file` | 자체 호스팅 GitLab 기본 URL + 토큰 파일(`read_api`); GitLab 그룹과 아카이브 프록시 활성화 |
| 10 | `projects.personal.github_user` | 공개 저장소가 Personal project 그룹에 합쳐지는 GitHub 사용자명 |
| 10 | `projects.personal.demo_file` | 예제 개인 항목 JSON 파일; 지정 시 API 호출 없음(데모/스크린샷) |
| — | `features.*` | 서브시스템별 ON/OFF 토글 (위 기능 토글 참고). 없으면 `true` |

기기 필드: `name`, `type` (`proxmox` | `nas` | `server`), `host_group`
(`host_groups` id와 일치해야 함), `ip`, `url` (Open 버튼 대상),
`tailscale_ip` (선택), `mac` (실제 MAC이면 `wol: true`일 때 WOL
활성화), `wol_time` / `poweroff_time` (버튼 라벨), 그리고 `poweroff`:
Proxmox 호스트는 `{"method": "command-file", "command_id": "host-a"}`
(리포터가 `/command/host-a`를 폴링), NAS는
`{"method": "ssh", "user": ..., "key": ..., "command": ...}`.

## 리포터 동작 방식

`report-stats.sh`는 Proxmox 호스트에서 1분마다 실행됩니다. 호스트 CPU
(`top`), 메모리 (`free`), 활성 스토리지 풀 (`pvesm status`), VM
(`qm list`, 템플릿 제외. 실행 중 VM IP는 QEMU 게스트 에이전트에서,
없으면 ARP 테이블에서)을 수집합니다. JSON 객체 하나를 `/stats`로
POST하고, 서버는 호스트명을 키로 저장해 IP로 기기와 매칭합니다.
보낸 뒤 스크립트는 `/command/<COMMAND_ID>`를 폴링합니다: 서버에 그
id의 대기 중 전원 끄기 플래그가 있으면 정확히 한 번 `poweroff`로
응답하고 스크립트가 `shutdown -h now`를 실행합니다.
`report-boot.sh`는 부팅 시 `/boot`로 POST해(재시도 포함) 페이지가
호스트가 올라온 시각을 보여줄 수 있게 합니다.

## 보안 주의 — 꼭 읽으세요

- **인증이 없습니다.** 페이지에 닿을 수 있는 누구나 토폴로지를 보고
  WOL / 전원 끄기를 누를 수 있습니다. 신뢰할 수 있는 LAN과/또는
  Tailscale 네트워크에서**만** 실행하고 포트를 그에 맞게 방화벽으로
  막으세요. 인터넷에 절대 노출하지 마세요. 원격 접속이 필요하면
  포트 포워딩이 아니라 Tailscale이나 VPN을 쓰세요.
- 전원 끄기는 문자 그대로의 본문 `confirm`이 필요하지만(페이지는 두
  번 묻습니다), 이는 공격자가 아니라 실수 방지용입니다. 실제 통제는
  네트워크 도달 가능성입니다.
- NAS SSH 키는 이 목적 전용이어야 하고, NAS sudoers 항목은 위처럼
  poweroff 명령만 허용해야 합니다.
- SNMPv2c 커뮤니티 문자열은 평문입니다. 읽기 전용 커뮤니티를 쓰고,
  NAS가 지원하면 SNMP를 상태 서버 주소로 제한하세요.
- 여기 NUT 접근은 읽기 전용(`LIST VAR` / `GET VAR`)이지만, NUT
  포트도 상태 서버로 제한하세요.
- `data/`에는 기기 인벤토리와 사용 기록이 들어 있습니다 — 폴더를
  비공개로 취급하세요. 채워진 `config.json`이나 `data/`를 공개
  저장소에 커밋하지 마세요. (이 패키지는 플레이스홀더만 포함합니다.)

## 커스터마이징

- **기기/링크**: `config.json`만 편집하세요 — 페이지는 API 페이로드로
  표, 필터, Tailscale 버튼, WOL 라벨을 만듭니다.
- **요금**: `rates`에 전력회사의 시간대별 요금을 설정하세요. 차트
  구간은 피크 16–21 / 준피크 15–16 & 21–24를 가정합니다 — 요금
  구간이 다르면 `page.html`(`drawChart`)의 구간 로직을 조정하세요.
- **외관**: 모든 스타일은 `page.html`의 `<style>` 블록에 있습니다.
  페이지는 1200px 고정 뷰포트를 써서 휴대폰에서는 축소된 데스크탑
  레이아웃이 됩니다.
- **NAS 브랜드**: 각 NAS 기기의 `nas_profile`을 설정하세요
  (`synology`, `qnap`, `truenas`, `unraid`, `omv`, `asustor`,
  `generic`) — 플랫폼별 설정은 설정 순서 Step 3 참고. 파서 단위
  테스트는 `tests/test_nas_parsers.py`에 있습니다
  (`python3 -m unittest discover -s tests`).
- **집 전체 데이터**: 전체 과정은 설정 순서 Step 6 참고 (PG&E Green
  Button 예시 포함). 일별 집계만 보관하세요 — 전력회사 내보내기에는
  계정 식별자가 들어 있는 경우가 많습니다.

## 문제 해결

- **페이지 첫 표시가 느림** — 서버는 상태를 캐시하고 백그라운드에서
  갱신합니다. 그래도 느리면 ping/SNMP가 타임아웃되는 기기를
  확인하세요 (꺼진 NAS는 SNMP에서 자동으로 건너뜁니다).
- **호스트 VM 목록이 비어 있음** — cron이 돌고 있나요? 호스트에서
  리포터를 수동으로 `curl`해 `/stats`가 `ok`를 반환하는지
  확인하세요. 설정의 기기 `ip`는 리포터가 보내는 소스 IP와
  일치해야 합니다.
- **VM IP가 비어 있음** — QEMU 게스트 에이전트를 활성화하세요
  (설정 순서 Step 2 참고). ARP 폴백은 VM이 최근에 호스트와 통신한
  적이 있어야 합니다.
- **UPS 패널 "Query failed"** — NUT에 닿는지 확인하세요: 상태
  서버에서 `upsc <name>@<host>`.
- **WOL이 깨우지 않음** — MAC, 대상 BIOS/NIC 설정에서 WOL 활성화,
  `broadcast`가 LAN과 맞는지 확인하세요. WOL은 일반적으로 서브넷을
  넘지 못합니다.
- **NAS 전원 끄기가 동작하지 않음** — 상태 서버에서 서비스 사용자로
  정확한 SSH 명령을 테스트하세요. sudoers 파일 권한(440)과 프로필
  명령(예: `sudo -n poweroff`, TrueNAS는 `sudo -n shutdown -p now`,
  Unraid는 root로 `poweroff`)이 비밀번호 프롬프트 없이 동작하는지
  확인하세요. TrueNAS/Unraid에서는 키가 플랫폼 방식(UI에 붙여넣은
  키 / `/boot/config/ssh/`)으로 설치됐는지, 덮어써지는 수동 편집
  `authorized_keys`가 아닌지 확인하세요.
- **Proxmox 전원 끄기가 동작하지 않음** — 호스트 리포터가 설정과
  같은 `COMMAND_ID`로 돌고 있어야 합니다. 플래그는 첫 폴링에서
  소비됩니다.
- **에너지 수치가 낮아 보임** — 와트는 부하% 기반 추정치입니다.
  `nominal_watts`를 UPS 와트 정격으로 설정하세요. 첫 부분 날짜는
  왜곡됩니다. `lab_start_date`를 첫 완전한 날짜로 설정하세요.

## 파일

| 파일 | 용도 |
|---|---|
| `server.py` | 상태 서버 (페이지 + API + WOL/전원 끄기) |
| `page.html` | 대시보드 페이지 |
| `ups-logger.py` | 분 단위 UPS 부하 로거 → `data/ups-usage.csv` |
| `report-stats.sh` | Proxmox 호스트 리포터 (통계 + 전원 끄기 폴링) |
| `report-boot.sh` | 부팅 완료 리포터 |
| `config.example.json` | 설정 템플릿 — `config.json`으로 복사 |
| `config.demo.json` | 스크린샷에 쓴 가상 데모 설정 (Atlas/Bravo 호스트, 192.168.7.x) — 처음 보기에 좋음 |
| `utility-daily.demo.json` | 데모 설정과 맞는 가상 집 전체 일별 합계 |
| `docs/screenshot*.png` | 데모 스크린샷 (모든 데이터 가상) |
| `utility-daily.example.json` | 집 전체 일별 합계 형식 예시 |
| `demo/projects-info/` | Projects 탭용 가상 데모 프로젝트 컬렉션(readme.md, zip, readme.pdf) |
| `demo/personal-demo.json` | 데모·스크린샷용 가상 Personal project 예제(GitLab/GitHub) |
| `tests/test_projects.py` | Projects 탭 파서와 데모 데이터 테스트 |
| `systemd/*.service` | 서버, 로거, 부팅 리포터 유닛 |

## 라이선스

MIT — `LICENSE` 참고. 사용하고, 포크하고, 홈랩에 맞게 고치세요.
