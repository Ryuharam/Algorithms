<div align="center">

<img src="assets/banner.svg" alt="Roofeleven — Algorithm Study" width="100%" />

<!-- CURRENT_WEEK:START -->

**[15주차 대시보드 바로가기 →](./2026-12-17/)**

<!-- CURRENT_WEEK:END -->

</div>

## 운영 규칙

| 항목 | 내용 |
| :--- | :--- |
| 주차 | 금요일 ~ 목요일 (KST) |
| 문제 출제 | 매주 1명씩 순환, 약 3문제, 플랫폼·유형 자유 |
| 출제 마감 | 해당 주차 시작 전 일요일 23:59 |
| 제출 마감 | 해당 주차 목요일 스터디 시작 전 |
| 스터디 | 매주 목요일, Discord 음성 채널 또는 대면 |
| 재풀이 | 과거에 풀었던 문제도 스터디에서 다시 풀기 |
| 코드 버전 | 서로 다른 코드 버전별 보존 |
| 마감 후 제출 | 원래 출제된 주차에 등록 |
| 미해결 문제 | 풀이 시도와 실패 원인을 MD로 기록 가능 |

## 멤버 및 출제 순서

| 순번 | 멤버 | GitHub |
| :---: | :--- | :--- |
| 01 | 원정재 | [Quart512](https://github.com/Quart512) |
| 02 | 유하람 | [Ryuharam](https://github.com/Ryuharam) |
| 03 | 이호준 | [HojuneLee0106](https://github.com/HojuneLee0106) |
| 04 | 김세령 | [kimSR0916](https://github.com/kimSR0916) |
| 05 | 이선우 | [Sen-Yu](https://github.com/Sen-Yu) |
| 06 | 박지원 | [dionypark](https://github.com/dionypark) |

마지막 순번이 끝나면 첫 번째 멤버부터 다시 시작합니다.

## 프로젝트 구조

토론 날짜로 된 폴더를 열면 해당 주차의 문제와 제출 현황을 볼 수 있습니다. 아래는 한 멤버의 제출 예시입니다.

```text
Algorithms/
├── README.md
└── 2026-12-17/
    ├── README.md          # 주차별 대시보드
    ├── problems.yml       # 출제자와 문제 목록
    └── 유하람/
        └── BOJ-1003/
            ├── solution.py
            └── 접근방식.md
```

## 문제 출제 방법

매주 금요일에 다음 주 폴더가 준비됩니다. 토론일은 폴더 날짜로 자동 입력됩니다. 백준과 프로그래머스는 `problems.yml`의 빈 따옴표 안에 **문제 제목과 URL**만 적으세요. 기본 세 칸 중 남는 칸은 비워 두고, 더 필요하면 두 줄을 복사하세요.

```yaml
# 입력 예시
problems:
  - title: "피보나치 함수"
    url: "https://www.acmicpc.net/problem/1003"
  - title: "완주하지 못한 선수"
    url: "https://school.programmers.co.kr/learn/courses/30/lessons/42576"
```

제목과 URL 중 하나만 입력한 문제는 **출제 중**으로 표시하고 집계에서 제외합니다. 작성한 문제마다 두 항목을 모두 채우면 **출제 완료**입니다. 다른 플랫폼은 각 문제에 `platform`(영문 대문자)과 `id`(고유 번호 또는 이름)도 적습니다.

## 풀이 제출 방법

토론 날짜 폴더 안에 본인 이름과 문제별로 폴더를 만들고, 아래 규칙에 맞춰 파일을 저장합니다.

| 구분 | 명명 규칙 | 예시 |
| :--- | :--- | :--- |
| 주차 폴더 | 토론일 `YYYY-MM-DD` | `2026-12-17` |
| 멤버 폴더 | 본인 이름 | `유하람` |
| 문제 폴더 | 문제 목록과 같은 `플랫폼-문제ID` | `BOJ-1003` |
| 정답 코드 | `solution`으로 시작하는 코드 파일 | `solution.py`, `Solution.java`, `solution_dp.cpp` |
| 풀이 또는 시도 기록 | 문제 폴더 바로 아래에 `.md` 파일 (선택) | `접근방식.md`, `README.md` |

### 플랫폼별 문제 폴더

| 플랫폼 | 문제 번호 기준 | 폴더 예시 |
| :--- | :--- | :--- |
| 백준 | 주소의 `/problem/` 뒤 숫자 | `BOJ-1003` |
| 프로그래머스 | 주소의 `/lessons/` 뒤 숫자 | `PRG-42576` |

예를 들어 프로그래머스 [완주하지 못한 선수](https://school.programmers.co.kr/learn/courses/30/lessons/42576)는 언어와 관계없이 `PRG-42576`을 사용합니다. 주소 끝의 `?language=python3` 같은 옵션은 제외합니다.

제출 경로 예시 — `2026-12-17/유하람/PRG-42576/solution.py`

정답 코드에만 `solution`을 붙입니다. 대소문자는 구분하지 않으며, 추가 풀이는 `solution_v2.py`처럼 자유롭게 구분합니다. 미완성 코드는 `draft.py`처럼 다른 이름으로 저장합니다. 같은 문제에 여러 버전을 제출해도 한 문제로 집계합니다. 제출 시각과 관계없이 정답 코드가 있으면 ● 제출, 정답 코드 없이 내용이 있는 `.md` 파일만 있으면 △ 풀이 시도, 둘 다 없으면 ○ 미제출로 표시합니다. 풀이 시도는 해결 수에 포함하지 않습니다.
