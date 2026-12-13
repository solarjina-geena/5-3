# Mini Git

파일 내용이 아니라 커밋의 메타데이터(누가, 언제, 어떤 메시지로, 어떤 부모 위에)를 기록하는 CLI 기반 Mini Git이다. 메모리 안에서만 동작하며, 프로그램을 끄면 데이터는 사라진다.

## 실행 방법

- Python 3.10 이상 (외부 라이브러리 설치 없음)
- 실행: `python main.py`
- 종료: `exit` 또는 `quit`

## 명령어

명령어는 대소문자를 구분하지 않는다. 공백이 들어간 인자는 따옴표로 감싼다.

| 명령어 | 하는 일 | 예시 |
| --- | --- | --- |
| `INIT <user_name>` | 저장소 초기화, `main` 브랜치 생성, HEAD와 사용자 설정 | `init "Alice"` |
| `BRANCH <branch_name>` | 현재 커밋을 가리키는 새 브랜치 생성 | `branch feature` |
| `SWITCH <branch_name>` | HEAD를 다른 브랜치로 이동 | `switch feature` |
| `COMMIT <message>` | HEAD를 부모로 새 커밋 생성, 역색인 갱신 | `commit "Add login feature"` |
| `LOG` | 부모가 항상 자식보다 먼저 나오게 출력 | `log` |
| `LOG --sort-by=date\|author` | 날짜 또는 작성자 기준 정렬 출력 | `log --sort-by=author` |
| `PATH <commit1> <commit2>` | 두 커밋 사이 최단 경로, 없으면 `No path` | `path a3b6c44 5b9bb68` |
| `ANCESTORS <commit_hash>` | 도달 가능한 모든 조상 | `ancestors 5b9bb68` |
| `SEARCH <keyword>` | 키워드가 들어간 커밋 검색 | `search "login"` |
| `SEARCH --author=<name>` | 작성자의 커밋 검색 | `search --author="Bob Lee"` |
| `USER <name>` | 저장소는 그대로 두고 현재 사용자만 변경 (추가 명령) | `user "Bob Lee"` |
| `MERGE <branch_name>` | 부모가 2개인 merge 커밋 생성 (보너스) | `merge feature` |
| `DIFF <file1> <file2>` | 두 텍스트 파일을 줄 단위로 비교 (보너스) | `diff old.txt new.txt` |
| `BENCH` | 정렬 알고리즘 2개의 실행 시간 비교 (보너스) | `bench` |
| `HELP` | 명령어 목록 | `help` |

## 파일 구조

| 파일 | 역할 |
| --- | --- |
| `main.py` | 엔트리 포인트. REPL 루프, 입력 파싱, 명령별 실행 함수, 출력 |
| `repository.py` | `Commit`, `Repository` 클래스(커밋 저장소, 브랜치, HEAD, 사용자) |
| `graph_algorithms.py` | 위상 정렬, BFS 최단 경로, 조상 탐색 |
| `sorting.py` | 직접 구현한 병합 정렬, 삽입 정렬 |
| `inverted_index.py` | `InvertedIndex` 클래스(키워드 색인, 작성자 색인) |
| `diff_tool.py` | LCS 기반 줄 단위 비교 |

## 설계 설명

### 1. 커밋 그래프와 DAG

커밋은 노드이고, 자식 커밋에서 부모 커밋으로 향하는 화살표가 간선이다. `Commit`은 `hash`, `message`, `author`, `timestamp`, `parents`를 가진다. 부모가 0개면 최초 커밋, 1개면 일반 커밋, 2개면 merge 커밋이다.

저장소는 `commits`(`hash -> Commit` dict)에 커밋을 담아 hash로 평균 O(1)에 찾는다. `children`(`부모 hash -> 자식 hash 목록`)도 함께 기록해 자식 방향 이동에 쓴다.

커밋 그래프가 DAG(방향성 비순환 그래프)인 이유는 두 가지다.

- 커밋을 만들 때 부모는 이미 존재하는 커밋 중에서만 고른다.
- 한번 만든 커밋의 부모는 바뀌지 않는다.

그래서 화살표는 항상 나중 커밋에서 먼저 커밋으로만 향하고, 따라가다 자기 자신으로 돌아오는 길이 생길 수 없다.

hash는 순번, 메시지, 작성자, 시각을 `sha1`에 넣은 값의 앞 7자리다. 이미 있는 값이면 다시 만드는 반복문으로 세션 내 중복을 막는다(`Repository._new_hash`).

### 2. LOG와 위상 정렬

"부모가 먼저 출력되는 로그"는 시간이 아니라 연결 관계를 기준으로 줄을 세워야 하므로 위상 정렬을 쓴다(`graph_algorithms.topological_order`, 칸 알고리즘).

1. 커밋마다 "아직 출력되지 않은 부모 수"를 센다.
2. 그 값이 0인 커밋(최초 커밋)을 대기열에 넣는다.
3. 대기열에서 하나 꺼내 출력하고, 그 자식들의 값을 1씩 줄인다.
4. 값이 0이 된 자식을 대기열에 넣는다.

부모가 전부 출력된 뒤에야 자식이 대기열에 들어가므로 부모가 항상 먼저 나온다. 시간복잡도는 O(V + E)다(V는 커밋 수, E는 부모 연결 수). `LOG`는 현재 브랜치만이 아니라 저장소의 모든 커밋을 출력한다.

### 3. PATH와 ANCESTORS

**PATH**는 부모-자식 연결을 방향 없는 간선으로 보고 BFS로 찾는다(`graph_algorithms.shortest_path`). BFS는 가까운 커밋부터 한 겹씩 넓혀 가므로, 간선 비용이 모두 같을 때 처음 구한 거리가 최단 거리다.

최단 경로가 여러 개일 때 사전순으로 가장 작은 경로를 고르기 위해 두 걸음으로 나눴다.

1. 도착 커밋에서 BFS를 돌려 모든 커밋의 "도착점까지 거리"를 구한다. 출발 커밋에 거리 값이 없으면 `No path`다.
2. 출발 커밋에서 시작해, 이웃 중 거리가 정확히 1 줄어드는 커밋만 후보로 삼고 그중 hash가 가장 작은 것으로 이동한다.

hash 길이가 모두 7자리로 같아서, 걸음마다 가장 작은 hash를 고르면 `h1->h2->...` 문자열 전체도 사전순으로 가장 작다.

**ANCESTORS**는 시작 커밋에서 부모 방향으로만 BFS로 따라가며 만나는 커밋을 모은다(`graph_algorithms.find_ancestors`). 방문한 hash를 `set`에 기록하므로, merge 커밋 때문에 같은 조상에 두 갈래로 도달해도 한 번만 출력된다. 시작 커밋 자신은 넣지 않는다. 두 탐색 모두 O(V + E)다.

### 4. 정렬 알고리즘

`sorted()`와 `list.sort()`를 쓰지 않고 `sorting.py`에 직접 구현했다. `key` 함수만 바꿔 날짜 기준과 작성자 기준에 같은 함수를 쓴다.

| 알고리즘 | 평균 | 최악 | 안정 정렬 | 쓰는 곳 |
| --- | --- | --- | --- | --- |
| 병합 정렬 `merge_sort` | O(n log n) | O(n log n) | 예 | `LOG --sort-by` |
| 삽입 정렬 `insertion_sort` | O(n²) | O(n²) | 예 | `BENCH` 비교용 |

병합 정렬은 목록을 반으로 나눠 각각 정렬한 뒤 합친다. 나누는 깊이가 log n이고 깊이마다 n개를 합치므로 입력과 상관없이 O(n log n)이다. 합칠 때 값이 같으면 왼쪽 항목을 먼저 꺼내므로(`<=`) 같은 값끼리의 원래 순서가 유지된다(안정 정렬).

- `date`: `(timestamp, 생성 순번)`으로 비교한다. 같은 초에 만든 커밋은 먼저 만든 것이 먼저 나온다.
- `author`: 작성자 이름으로 비교한다. 같은 작성자의 커밋은 안정 정렬 덕분에 만든 순서대로 나온다.

### 5. 역색인

`InvertedIndex`는 두 개의 dict를 가진다.

- `keyword_index`: 소문자 단어 -> 커밋 hash 목록
- `author_index`: 작성자 이름 -> 커밋 hash 목록

`COMMIT`(과 `MERGE`)할 때 메시지를 `lower().split()`으로 나눠 단어마다 hash를 추가한다. `SEARCH`는 커밋 전체를 훑지 않고 dict에서 바로 꺼낸다.

| 방식 | 검색 한 번의 비용 | 설명 |
| --- | --- | --- |
| 순회 검색 | O(N × L) | 커밋 N개의 메시지(평균 길이 L)를 전부 읽는다 |
| 역색인 | 평균 O(1) + 결과 수 k | dict에서 키워드를 한 번 찾고 결과 k개만 출력한다 |

대가는 커밋할 때마다 메시지의 단어 수만큼 드는 갱신 비용과 추가 메모리다.

## 직접 정한 규칙

과제가 자유로 둔 부분은 아래처럼 정했다.

| 항목 | 규칙 | 이유 |
| --- | --- | --- |
| `INIT`을 두 번 실행 | 저장소를 새로 초기화 | 과제의 "저장소 초기화"라는 표현에 맞다 |
| `USER <name>` 추가 | 저장소는 두고 사용자만 변경 | `INIT`이 저장소를 비우면 작성자가 한 명뿐이라 작성자 정렬과 검색을 시험할 수 없다 |
| 커밋이 없을 때 `BRANCH` | 허용 | 서로 연결되지 않은 커밋을 만들어 `No path`를 실제로 확인할 수 있다 |
| `LOG`의 `[브랜치]` 표시 | 커밋이 만들어진 브랜치 | 과제 예시의 표기와 같다 |
| 여러 단어 키워드 | 단어별 결과의 교집합 | 색인만으로 처리할 수 있다 |
| 키워드 일치 방식 | 단어 단위 완전 일치, 대소문자 무시 | 과제의 최소 기준(공백 분리, 소문자 정규화)을 따른다. `log`는 `login`을 찾지 못한다 |
| 작성자 이름 | 대소문자 구분 | `INIT`, `USER`에 넣은 이름 그대로 색인한다 |
| 검색 결과 순서 | 커밋 생성 순서 | 색인에 추가된 순서와 같다 |
| `PATH`의 두 hash가 같음 | 그 커밋 하나만 출력 | 간선 0개짜리 경로다 |
| 조상이 없는 커밋 | `No ancestors` | 빈 출력보다 분명하다 |
| `MERGE` 대상이 이미 포함됨 | `Already up to date.` | 대상 커밋이 현재 커밋과 같거나 조상이면 합칠 것이 없다 |

오류 메시지는 다음과 같다.

| 상황 | 출력 |
| --- | --- |
| 인자 개수나 옵션 형식이 틀림, 따옴표가 닫히지 않음, 빈 메시지 | `Invalid args` |
| 없는 브랜치 | `Unknown branch: <name>` |
| 없는 커밋 hash | `Unknown commit: <hash>` |
| `INIT` 전에 다른 명령 | `Not initialized. Run: INIT <user_name>` |
| 이미 있는 브랜치 이름 | `Branch already exists: <name>` |
| 모르는 명령어 | `Unknown command: <입력>` |
| 자기 자신과 병합 | `Cannot merge a branch into itself` |
| 커밋이 없는 브랜치와 병합 | `Nothing to merge` |
| `DIFF`에서 파일을 읽을 수 없음 | `File not found: <경로>` |

## 실행 결과

아래는 프로그램을 실제로 실행해 얻은 출력이다. hash와 시각은 실행할 때마다 달라진다.

### 시나리오 1: 기본 흐름

```
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit "Initial commit"
[main c658c56] Initial commit

mini-git> branch feature
Created branch: feature

mini-git> switch feature
Switched to branch: feature

mini-git> commit "Add login feature"
[feature ee34d24] Add login feature

mini-git> switch main
Switched to branch: main

mini-git> commit "Add payment feature"
[main 5ba9068] Add payment feature

mini-git> log
commit c658c56 (Alice, 2026-12-13 15:39:03) [main]
Initial commit
commit ee34d24 (Alice, 2026-12-13 15:39:03) [feature]
Add login feature
commit 5ba9068 (Alice, 2026-12-13 15:39:03) [main]
Add payment feature

mini-git> path c658c56 5ba9068
Path: c658c56 -> 5ba9068

mini-git> path ee34d24 5ba9068
Path: ee34d24 -> c658c56 -> 5ba9068

mini-git> ancestors 5ba9068
Ancestors of 5ba9068 (1 commit):
- c658c56: Initial commit

mini-git> ancestors c658c56
No ancestors

mini-git> search "login"
Found 1 commit:
- ee34d24: Add login feature

mini-git> log --sort-by=author
commit c658c56 (Alice, 2026-12-13 15:39:03) [main]
Initial commit
commit ee34d24 (Alice, 2026-12-13 15:39:03) [feature]
Add login feature
commit 5ba9068 (Alice, 2026-12-13 15:39:03) [main]
Add payment feature
```

- `log`에서 `Initial commit`이 나머지 둘보다 먼저 나온다.
- `path`의 두 번째 결과는 자식 방향 이동이 포함된 경로다.

### 시나리오 2: 연결되지 않은 커밋과 No path

```
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> branch other
Created branch: other

mini-git> commit "Root one"
[main 1678d7a] Root one

mini-git> switch other
Switched to branch: other

mini-git> commit "Root two"
[other 3ba7ace] Root two

mini-git> path 1678d7a 3ba7ace
No path

mini-git> log
commit 1678d7a (Alice, 2026-12-13 15:39:03) [main]
Root one
commit 3ba7ace (Alice, 2026-12-13 15:39:03) [other]
Root two
```

### 시나리오 3: 검색과 정렬

```
mini-git> INIT "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> COMMIT "Add login feature"
[main dd0f4f8] Add login feature

mini-git> commit "Fix login bug"
[main 024e5ec] Fix login bug

mini-git> user "Bob Lee"
Current user: Bob Lee

mini-git> commit "Add payment feature"
[main 0333742] Add payment feature

mini-git> user Alice
Current user: Alice

mini-git> commit "Update docs"
[main 2df49ad] Update docs

mini-git> SEARCH LOGIN
Found 2 commits:
- dd0f4f8: Add login feature
- 024e5ec: Fix login bug

mini-git> search Login
Found 2 commits:
- dd0f4f8: Add login feature
- 024e5ec: Fix login bug

mini-git> search "add login"
Found 1 commit:
- dd0f4f8: Add login feature

mini-git> search nothing
Found 0 commits.

mini-git> search --author=Alice
Found 3 commits:
- dd0f4f8: Add login feature
- 024e5ec: Fix login bug
- 2df49ad: Update docs

mini-git> search --author="Bob Lee"
Found 1 commit:
- 0333742: Add payment feature

mini-git> log --sort-by=author
commit dd0f4f8 (Alice, 2026-12-13 15:39:03) [main]
Add login feature
commit 024e5ec (Alice, 2026-12-13 15:39:03) [main]
Fix login bug
commit 2df49ad (Alice, 2026-12-13 15:39:03) [main]
Update docs
commit 0333742 (Bob Lee, 2026-12-13 15:39:03) [main]
Add payment feature

mini-git> log --sort-by=date
commit dd0f4f8 (Alice, 2026-12-13 15:39:03) [main]
Add login feature
commit 024e5ec (Alice, 2026-12-13 15:39:03) [main]
Fix login bug
commit 0333742 (Bob Lee, 2026-12-13 15:39:03) [main]
Add payment feature
commit 2df49ad (Alice, 2026-12-13 15:39:03) [main]
Update docs
```

### 시나리오 4: 잘못된 입력

```
mini-git> commit "x"
Not initialized. Run: INIT <user_name>

mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit
Invalid args

mini-git> commit "abc
Invalid args

mini-git> commit ""
Invalid args

mini-git> commit "First"
[main 5209da9] First

mini-git> switch nope
Unknown branch: nope

mini-git> branch main
Branch already exists: main

mini-git> path zzzzzzz 5209da9
Unknown commit: zzzzzzz

mini-git> ancestors zzzzzzz
Unknown commit: zzzzzzz

mini-git> log --sort-by=size
Invalid args

mini-git> log extra args
Invalid args

mini-git> search
Invalid args

mini-git> search --writer=Bob
Invalid args

mini-git> hello
Unknown command: hello

mini-git> path 5209da9 5209da9
Path: 5209da9
```

## 보너스 과제

### Merge

브랜치가 갈라졌다 합쳐지는 마름모 모양에서 세 가지를 확인했다.

```
mini-git> init "Alice"
Initialized repository.
Current branch: main
Current user: Alice

mini-git> commit "A"
[main 3d3b259] A

mini-git> branch feature
Created branch: feature

mini-git> commit "B"
[main 5542d46] B

mini-git> switch feature
Switched to branch: feature

mini-git> commit "C"
[feature c996eaa] C

mini-git> switch main
Switched to branch: main

mini-git> merge feature
[main 09b9a13] Merge branch 'feature' into main
Parents: 5542d46, c996eaa

mini-git> log
commit 3d3b259 (Alice, 2026-12-13 15:39:03) [main]
A
commit 5542d46 (Alice, 2026-12-13 15:39:03) [main]
B
commit c996eaa (Alice, 2026-12-13 15:39:03) [feature]
C
commit 09b9a13 (Alice, 2026-12-13 15:39:03) [main]
Merge branch 'feature' into main

mini-git> ancestors 09b9a13
Ancestors of 09b9a13 (3 commits):
- 5542d46: B
- c996eaa: C
- 3d3b259: A

mini-git> path 3d3b259 09b9a13
Path: 3d3b259 -> 5542d46 -> 09b9a13

mini-git> path 5542d46 c996eaa
Path: 5542d46 -> 09b9a13 -> c996eaa

mini-git> merge feature
Already up to date.

mini-git> merge main
Cannot merge a branch into itself

mini-git> merge nope
Unknown branch: nope

mini-git> search merge
Found 1 commit:
- 09b9a13: Merge branch 'feature' into main
```

- `log`: merge 커밋이 두 부모(B, C)보다 뒤에 나온다.
- `ancestors`: A에 두 갈래로 도달하지만 한 번만 나온다.
- `path`: 길이가 같은 경로가 둘일 때, 중간 커밋의 hash가 사전순으로 작은 경로가 나온다.

### 정렬 알고리즘 성능 비교

`BENCH`는 같은 무작위 정수 목록을 두 정렬 함수에 넣고 `time.perf_counter()`로 시간을 잰다.

| 입력 크기 n | 병합 정렬(초) | 삽입 정렬(초) |
| ---: | ---: | ---: |
| 500 | 0.00052 | 0.00358 |
| 1000 | 0.00117 | 0.01592 |
| 2000 | 0.00252 | 0.06304 |
| 4000 | 0.00563 | 0.24738 |

입력이 500개에서 4000개로 8배가 될 때 병합 정렬은 약 11배, 삽입 정렬은 약 69배 느려졌다. O(n²)이면 8배 입력에서 64배, O(n log n)이면 8배보다 조금 큰 배수가 예상되며 측정값도 그 경향을 따른다. 측정값은 컴퓨터와 실행 시점에 따라 달라진다.

### Diff

`difflib` 없이 최장 공통 부분 수열(LCS)을 동적 계획법으로 구해 줄 단위로 비교한다(`diff_tool.diff_lines`). 공통 줄은 앞에 공백, 첫 파일에만 있는 줄은 `-`, 둘째 파일에만 있는 줄은 `+`로 표시한다. 시간복잡도는 두 파일의 줄 수를 n, m이라 할 때 O(n × m)이다.

```
mini-git> diff old.txt new.txt
  apple
- banana
+ blueberry
  cherry
  date
+ elderberry

mini-git> diff old.txt missing.txt
File not found: missing.txt
```

## 제약 사항 확인

- `sorted()`, `list.sort()`를 쓰지 않았다.
- 그래프 전용 라이브러리를 쓰지 않았다. 표준 라이브러리는 `hashlib`, `datetime`, `time`, `random`만 쓴다.
- 탐색, 정렬, 인덱싱 로직은 각각 `graph_algorithms.py`, `sorting.py`, `inverted_index.py`에 분리했다.
- 파일 저장, 네트워크, 파일 내용 추적은 구현하지 않았다.

## 참고 문서

- [과제가이드](docs/5-3%20과제가이드.md): 미션 요구 사항, 핵심 개념, 구현 순서, 체크리스트
- [코딩 설명서](docs/5-3%20코딩%20설명서.md): 파일별·함수별 코드 설명
